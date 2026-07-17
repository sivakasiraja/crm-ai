from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from app.models import Interaction, Material, Sample
from app.settings import settings


def _safe_str(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _parse_json_obj(raw: str) -> dict[str, Any]:
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object")
    return parsed


def _dedupe_preserve(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for x in items:
        if x in seen:
            continue
        seen.add(x)
        out.append(x)
    return out


def material_recommendation_logic(state: Any, db: Session) -> Any:
    """Recommend and attach Materials/Samples to the active interaction.

    Expected state:
      - state.user_message: the request to satisfy
      - state.active_interaction_id: interaction we should attach rows to

    Updates:
      - state.chat_reply
    Inserts:
      - Material rows (name) for the interaction
      - Sample rows (name) for the interaction
    """

    print("Entered material_recommendation_logic")
    print("active_interaction_id =", state.get("active_interaction_id"))
    print("interaction =", state.get("interaction"))

    request = state.get("user_message")

    # Backward/forward compatible Groq API key lookup.
    # The Settings model currently uses `GROQ_API_KEY`; some older code may reference `groq_api_key`.
    groq_api_key = getattr(settings, "groq_api_key", None) or getattr(settings, "GROQ_API_KEY", None)

    interaction_id = state.get("active_interaction_id")


    if not isinstance(request, str) or not request.strip():
        print("EXIT: missing request message")
        state["database_status"] = "error"
        state["chat_reply"] = "Missing request message for material recommendation."
        return state

    if not interaction_id:
        print("EXIT: active_interaction_id is None")
        print("STATE KEYS:", list(state.keys()))
        print("active_interaction_id:", state.get("active_interaction_id"))
        print("interaction:", state.get("interaction"))
        print("database_status:", state.get("database_status"))
        state["database_status"] = "partial"
        state["chat_reply"] = "Cannot recommend materials: no active interaction id."
        return state


    # Groq API key is optional: if missing, skip LLM-based recommendations gracefully.
    groq_api_key = getattr(settings, "groq_api_key", None) or getattr(settings, "GROQ_API_KEY", None)
    if not groq_api_key:
        print("WARN: missing GROQ API key; skipping material recommendations")
        state["database_status"] = "partial"
        state["chat_reply"] = "Material recommendations skipped: missing Groq API key."
        # Let the graph continue; return an empty recommendation result.
        state["final_response"] = "material_recommendation_tool skipped (missing GROQ api key)"
        state["interaction"] = {
            **(state.get("interaction") or {}),
            # ensure frontend-safe shape
            "materials_shared": (state.get("interaction") or {}).get("materials_shared"),
            "samples_distributed": (state.get("interaction") or {}).get("samples_distributed", []),
        }
        return state



    interaction = db.scalar(select(Interaction).where(Interaction.id == int(interaction_id)))
    if not interaction:
        state["database_status"] = "error"
        state["chat_reply"] = "Cannot recommend materials: interaction not found."
        return state

    materials_rows = db.scalars(select(Material).order_by(Material.name.asc())).all()
    samples_rows = db.scalars(select(Sample).order_by(Sample.name.asc())).all()

    material_names = _dedupe_preserve([m.name for m in materials_rows if _safe_str(m.name)])
    sample_names = _dedupe_preserve([s.name for s in samples_rows if _safe_str(s.name)])

    materials_list = material_names or []
    samples_list = sample_names or []

    prompt = (
        "You are a pharma sales rep assistant.\n"
        "Given the request below, select relevant items from the EXACT lists provided. "
        "You MUST NOT invent or return any item name that is not present in the lists.\n\n"
        f"Request: {request.strip()}\n\n"
        f"Available Materials (choose from this only): {json.dumps(materials_list)}\n"
        f"Available Samples (choose from this only): {json.dumps(samples_list)}\n\n"
        "Return ONLY valid JSON with this shape:\n"
        '{"materials": [string...], "samples": [string...], "reply": string}\n'
        "Rules:\n"
        "- 'materials' must be a subset of Available Materials\n"
        "- 'samples' must be a subset of Available Samples\n"
        "- Each array may be empty []\n"
        "- reply should be a short human sentence for the UI, e.g. 'Added X and Y based on the request.'"
    )

    # Use configured Groq model (no hardcoding). If missing, fall back to a sensible default.
    groq_model = getattr(settings, "GROQ_MODEL", None)
    if not groq_model:
        print("WARN: settings.GROQ_MODEL is not configured; falling back to 'llama-3.3-70b-versatile'")
        groq_model = "llama-3.3-70b-versatile"

    groq = ChatGroq(api_key=groq_api_key, model=groq_model, temperature=0)

    messages = [
        SystemMessage(content="You only output strict JSON."),
        HumanMessage(content=prompt),
    ]

    try:
        response = groq.invoke(messages)
        content = getattr(response, "content", None) or str(response)
    except Exception as e:
        # Non-fatal: Groq can reject decommissioned models / time out / auth errors.
        print("ERROR: Groq invoke failed in material_recommendation_logic:", repr(e))
        state["database_status"] = "unavailable"
        state["chat_reply"] = "Material recommendations are unavailable right now."
        state["final_response"] = "material_recommendation_tool groq unavailable"
        # Continue graph execution with empty recommendation sets (no inserts).
        state["interaction"] = {
            **(state.get("interaction") or {}),
            "materials_shared": (state.get("interaction") or {}).get("materials_shared"),
            "samples_distributed": (state.get("interaction") or {}).get("samples_distributed", []),
        }
        return state


    try:
        parsed = _parse_json_obj(content)
    except Exception:
        # fallback: try to locate first '{' ... last '}'
        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                parsed = _parse_json_obj(content[start : end + 1])
            except Exception:
                parsed = {"materials": [], "samples": [], "reply": "Unable to recommend materials."}
        else:
            parsed = {"materials": [], "samples": [], "reply": "Unable to recommend materials."}

    requested_materials = parsed.get("materials")
    requested_samples = parsed.get("samples")
    reply = _safe_str(parsed.get("reply")) or "Materials/Samples recommendation complete."

    if not isinstance(requested_materials, list):
        requested_materials = []
    if not isinstance(requested_samples, list):
        requested_samples = []

    # enforce subset to guarantee we never insert unknowns
    requested_materials = _dedupe_preserve([x for x in requested_materials if _safe_str(x)])
    requested_samples = _dedupe_preserve([x for x in requested_samples if _safe_str(x)])

    material_set = set(material_names)
    sample_set = set(sample_names)

    selected_materials = [x for x in requested_materials if x in material_set]
    selected_samples = [x for x in requested_samples if x in sample_set]

    # Insert rows against this interaction.
    try:
        # Avoid duplicates for the same interaction by checking existing rows.
        existing_material_names = set(
            db.scalars(
                select(Material.name).where(Material.interaction_id == interaction.id)
            ).all()
        )
        existing_sample_names = set(
            db.scalars(select(Sample.name).where(Sample.interaction_id == interaction.id)).all()
        )

        for name in selected_materials:
            if name in existing_material_names:
                continue
            db.add(Material(interaction_id=interaction.id, name=name))

        for name in selected_samples:
            if name in existing_sample_names:
                continue
            db.add(Sample(interaction_id=interaction.id, name=name, quantity=None))

        db.commit()
    except Exception as e:
        db.rollback()
        state["database_status"] = "error"
        state["chat_reply"] = f"Failed to attach materials/samples: {e}"
        return state

    state["database_status"] = "success"
    state["chat_reply"] = reply
    state["final_response"] = "material_recommendation_tool complete"

    # Also update interaction object in state for frontend
    try:
        updated = db.scalar(
            select(Interaction).where(Interaction.id == interaction.id)
        )
        # reload materials/samples names for convenience
        mats = db.scalars(select(Material).where(Material.interaction_id == interaction.id)).all()
        samps = db.scalars(select(Sample).where(Sample.interaction_id == interaction.id)).all()
        state["interaction"] = {
            **(state.get("interaction") or {}),
            "id": updated.id if updated else interaction.id,
            # frontend expects arrays of strings
            "materials_shared": [m.name for m in mats] if mats else [],
            "samples_distributed": [s.name for s in samps],
        }

    except Exception:
        pass

    return state

