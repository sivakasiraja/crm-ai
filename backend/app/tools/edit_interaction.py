from __future__ import annotations

from datetime import datetime, UTC
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import HCP, Interaction

import os
import json
import re
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

from app.settings import settings


def _safe_str(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)


def _extract_json_text(raw: str) -> str:
    m = _CODE_FENCE_RE.search(raw)
    if m:
        return m.group(1).strip()
    return raw.strip()


def _parse_json(raw: str) -> dict[str, Any]:
    parsed = json.loads(_extract_json_text(raw))
    if not isinstance(parsed, dict):
        raise ValueError("Parsed JSON is not an object")
    return parsed


def _load_prompt() -> str:
    base = os.path.dirname(os.path.dirname(__file__))
    path = os.path.join(base, "prompts", "diff_extraction_prompt.txt")
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()


def _normalize_sentiment(v: Any) -> str | None:
    s = _safe_str(v)
    if not s:
        return None
    s_lower = s.lower()
    if "positive" in s_lower:
        return "positive"
    if "negative" in s_lower:
        return "negative"
    if "neutral" in s_lower:
        return "neutral"
    return None


def _ensure_array_list(v: Any) -> list[str] | None:
    if v is None:
        return None
    if isinstance(v, list):
        return [x for x in (_safe_str(x) for x in v) if x]

    # defensively support legacy scalar values
    s = _safe_str(v)
    return [s] if s else None


def _build_interaction_out(db_interaction: Interaction) -> dict[str, Any]:
    hcp_record = db_interaction.hcp

    return {
        "id": db_interaction.id,
        "hcp": {
            "id": hcp_record.id,
            "name": hcp_record.name,
            "specialty": hcp_record.specialty,
            "hospital": hcp_record.hospital,
            "city": hcp_record.city,
            "created_at": hcp_record.created_at,
        }
        if hcp_record
        else None,
        "interaction_type": db_interaction.interaction_type,
        "date": db_interaction.date,
        "time": db_interaction.time,
        "attendees": _ensure_array_list(db_interaction.attendees),
        "topics": _ensure_array_list(db_interaction.topics),
        "sentiment": db_interaction.sentiment,
        "outcome": db_interaction.outcome,
        "followup": db_interaction.followup,
        "materials_shared": _ensure_array_list(db_interaction.materials_shared),
        "created_at": db_interaction.created_at,
        "updated_at": db_interaction.updated_at,
    }


def edit_interaction_logic(state: Any, db: Session) -> Any:
    user_message = state.get("user_message")
    active_id = state.get("active_interaction_id")

    if not isinstance(user_message, str) or not user_message.strip():
        state["database_status"] = "error"
        state["chat_reply"] = "Unable to edit: missing user_message."
        return state

    if not active_id:
        state["database_status"] = "partial"
        state["chat_reply"] = "No active interaction selected to edit."
        return state

    # Load existing interaction
    db_interaction = db.scalar(
        select(Interaction).where(Interaction.id == int(active_id))
    )
    if not db_interaction:
        state["database_status"] = "partial"
        state["chat_reply"] = "Active interaction not found."
        return state

    # Ensure relationship loaded (HCP)
    hcp_record = db.scalar(select(HCP).where(HCP.id == db_interaction.hcp_id))
    db_interaction.hcp = hcp_record  # type: ignore[attr-defined]

    existing = {
        "interaction_type": db_interaction.interaction_type,
        "date": db_interaction.date,
        "time": db_interaction.time,
        "attendees": db_interaction.attendees,
        "topics": db_interaction.topics,
        "sentiment": db_interaction.sentiment,
        "outcome": db_interaction.outcome,
        "followup": db_interaction.followup,
        "materials_shared": db_interaction.materials_shared,
    }

    from app.utils.dates import resolve_relative_date

    prompt_template = _load_prompt()
    today_iso = datetime.now(UTC).date().isoformat()

    prompt = prompt_template.format(
        existing=json.dumps(existing, default=str),
        today=today_iso,
        user_message=user_message.strip(),
    )

    if not settings.GROQ_API_KEY:
        state["database_status"] = "error"
        state["chat_reply"] = "Cannot edit interaction: missing GROQ_API_KEY."
        return state

    groq = ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model=settings.GROQ_MODEL,
        temperature=0,
    )

    messages = [
        SystemMessage(content="You extract only changed fields as JSON."),
        HumanMessage(content=prompt),
    ]

    response = groq.invoke(messages)
    content = getattr(response, "content", None) or str(response)

    try:
        changed = _parse_json(content)
    except Exception as e:
        state["database_status"] = "error"
        state["chat_reply"] = f"Failed to parse AI response: {e}"
        return state

    allowed_keys = {
        "interaction_type",
        "date",
        "time",
        "attendees",
        "topics",
        "sentiment",
        "outcome",
        "followup",
        "materials_shared",
    }

    # Filter + normalize
    scalar_updates: dict[str, Any] = {}

    for k, v in changed.items():
        if k not in allowed_keys:
            continue

        if k == "sentiment":
            nv = _normalize_sentiment(v)
            if nv:
                scalar_updates[k] = nv
            continue

        # attendees/topics/materials_shared are JSON arrays in DB
        if k in {"attendees", "topics", "materials_shared"}:
            if v is None:
                continue

            from app.utils.json_arrays import normalize_json_array_value

            scalar_updates[k] = normalize_json_array_value(v)
            continue



        # scalar fields

        sv = _safe_str(v)
        if k == "date" and sv is None:
            continue
        if sv is None:
            continue
        if k == "date":
            sv = resolve_relative_date(sv) or sv
        scalar_updates[k] = sv

    if not scalar_updates:
        state["database_status"] = "success"
        state["chat_reply"] = "No changes detected."
        state["interaction"] = _build_interaction_out(db_interaction)
        state["final_response"] = "No fields changed."
        return state

    # Apply updates
    try:
        updated_fields: list[str] = []
        for k, v in scalar_updates.items():
            if getattr(db_interaction, k) != v:
                setattr(db_interaction, k, v)
                updated_fields.append(k)

        db.add(db_interaction)
        db.commit()
        db.refresh(db_interaction)
    except Exception as e:
        db.rollback()
        state["database_status"] = "error"
        state["chat_reply"] = f"Failed to update interaction: {e}"
        return state

    updated_out = _build_interaction_out(db_interaction)
    state["interaction"] = updated_out

    # Confirm changes
    if not updated_fields:
        state["chat_reply"] = "No changes detected."
    else:
        changed_human = [field.replace("_", " ").title() for field in updated_fields]
        state["chat_reply"] = "Updated: " + ", ".join(changed_human) + "."

    state["database_status"] = "success"
    state["final_response"] = "edit_interaction_tool complete"
    return state

