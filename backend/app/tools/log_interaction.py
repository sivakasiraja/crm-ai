from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import HCP, Interaction, Material, Sample
from app.services.groq import extract_interaction


def _safe_str(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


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


def _extract_detected_fields(extracted: dict[str, Any]) -> list[str]:
    detected: list[str] = []
    mapping = [
        ("hcp_name", "Doctor"),
        ("date", "Date"),
        ("time", "Time"),
        ("interaction_type", "Interaction type"),
        ("sentiment", "Sentiment"),
        ("materials", "Materials"),
        ("samples", "Samples"),
        ("outcome", "Outcome"),
        ("followup", "Follow-up"),
        ("attendees", "Attendees"),
        ("topics", "Topics"),
    ]
    for key, label in mapping:
        if key in extracted and _safe_str(extracted.get(key)):
            detected.append(label)
    return detected


def log_interaction_logic(state, db: Session) -> Any:

    """Implements the actual DB write + state updates.

    `state` is the LangGraph CRMState.
    """

    print("Entered log_interaction_logic")

    user_message = state.get("user_message")

    if not isinstance(user_message, str) or not user_message.strip():
        state["database_status"] = "error"
        state["final_response"] = "Missing user_message"
        state["chat_reply"] = "Unable to log interaction: missing message."
        return state

    extracted = extract_interaction(user_message.strip())
    state["extracted_data"] = extracted

    hcp_name = _safe_str(extracted.get("hcp_name"))

    selected_hcp: dict[str, Any] = {}
    hcp_id: int | None = None

    if hcp_name:
        # fuzzy match by substring
        q = (
            select(HCP)
            .where(HCP.name.ilike(f"%{hcp_name}%"))
            .order_by(HCP.name.asc())
            .limit(1)
        )
        hcp = db.scalar(q)
        if hcp:
            hcp_id = hcp.id
            selected_hcp = {
                "hcp_id": hcp.id,
                "record": hcp,
                "id": hcp.id,
                "full_name": hcp.name,
            }

    # If no HCP found, we cannot create a row (Interaction requires hcp_id)
    if not hcp_id:
        detected = _extract_detected_fields(extracted)
        state["database_status"] = "partial"
        state["final_response"] = "HCP not found"
        state["chat_reply"] = (
            "Interaction captured but not saved. Missing matching HCP. "
            f"Detected: {', '.join(detected) if detected else 'None'}."
        )
        state["selected_hcp"] = {}
        return state

    # Sensible defaults
    interaction_type = _safe_str(extracted.get("interaction_type")) or "Meeting"
    sentiment = _normalize_sentiment(extracted.get("sentiment"))

    from app.utils.dates import resolve_relative_date

    date = _safe_str(extracted.get("date"))
    if date is not None:
        date = resolve_relative_date(date) or date

    time = _safe_str(extracted.get("time"))




    # attendees/topics are stored as JSON arrays in DB
    attendees = extracted.get("attendees")
    topics = extracted.get("topics")

    from app.utils.json_arrays import normalize_json_array_value

    attendees = normalize_json_array_value(attendees)
    topics = normalize_json_array_value(topics)


    outcome = _safe_str(extracted.get("outcome"))

    followup = _safe_str(extracted.get("followup"))

    materials_payload = extracted.get("materials")
    materials_shared = None
    if isinstance(materials_payload, list):
        materials_shared = [_safe_str(m) for m in materials_payload]
        materials_shared = [m for m in materials_shared if m]
    else:
        s = _safe_str(materials_payload)
        materials_shared = [s] if s else None


    samples_payload = extracted.get("samples")

    # Create Interaction
    # normalize attendees/topics into list[str] or None
    if isinstance(attendees, str):
        attendees = [attendees] if attendees.strip() else None
    elif attendees is not None and not isinstance(attendees, list):
        attendees = None

    if isinstance(topics, str):
        topics = [topics] if topics.strip() else None
    elif topics is not None and not isinstance(topics, list):
        topics = None

    if isinstance(attendees, list):
        attendees = [_safe_str(x) for x in attendees]
        attendees = [x for x in attendees if x]

    if isinstance(topics, list):
        topics = [_safe_str(x) for x in topics]
        topics = [x for x in topics if x]

    db_interaction = Interaction(

        hcp_id=hcp_id,
        interaction_type=interaction_type,
        date=date,
        time=time,
        attendees=attendees,
        topics=topics,

        sentiment=sentiment,
        outcome=outcome,
        followup=followup,
        materials_shared=materials_shared,
    )

    try:
        db.add(db_interaction)
        db.flush()  # get interaction id without full commit yet

        # Materials rows (if provided)
        if materials_payload:
            material_names: list[str] = []
            if isinstance(materials_payload, list):
                material_names = [_safe_str(m) for m in materials_payload if _safe_str(m)]
            else:
                s = _safe_str(materials_payload)
                if s:
                    material_names = [s]

            for name in material_names:
                db.add(Material(interaction_id=db_interaction.id, name=name))

        # Samples rows (if provided)
        if samples_payload:
            # Allow both list[str] and list[{name, quantity}]
            if isinstance(samples_payload, list):
                for item in samples_payload:
                    if isinstance(item, dict):
                        name = _safe_str(item.get("name"))
                        qty_raw = item.get("quantity")
                        qty = None
                        if qty_raw is not None:
                            try:
                                qty = int(qty_raw)
                            except Exception:
                                qty = None
                        if name:
                            db.add(Sample(interaction_id=db_interaction.id, name=name, quantity=qty))
                    else:
                        name = _safe_str(item)
                        if name:
                            db.add(Sample(interaction_id=db_interaction.id, name=name, quantity=None))
            else:
                # scalar fallback
                name = _safe_str(samples_payload)
                if name:
                    db.add(Sample(interaction_id=db_interaction.id, name=name, quantity=None))

        db.commit()
        db.refresh(db_interaction)

    except Exception as e:
        db.rollback()
        state["database_status"] = "error"
        detected = _extract_detected_fields(extracted)
        state["chat_reply"] = (
            "Failed to log interaction. "
            f"Detected: {', '.join(detected) if detected else 'None'}."
        )
        state["final_response"] = f"DB error: {e}"
        return state

    # Set selected_hcp and state.interaction (dict matching InteractionOut-ish schema)
    hcp_record = db.scalar(select(HCP).where(HCP.id == hcp_id))
    selected_hcp = {"hcp_id": hcp_id, "record": hcp_record} if hcp_record else {}

    state["selected_hcp"] = selected_hcp
    state["active_interaction_id"] = db_interaction.id
    print("=" * 60)
    print("LOG TOOL")
    print("Interaction ID:", db_interaction.id)
    print("State active_interaction_id:", state.get("active_interaction_id"))
    print("=" * 60)
    print("LOG TOOL -> active_interaction_id:", state.get("active_interaction_id"))


    # Confirm state leaving the node before returning to the graph.
    print("Created interaction:", db_interaction.id)
    print("Returning state active_interaction_id:", state.get("active_interaction_id"))


    state["interaction"] = {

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
        "attendees": db_interaction.attendees,
        "topics": db_interaction.topics,
        "sentiment": db_interaction.sentiment,
        "outcome": db_interaction.outcome,
        "followup": db_interaction.followup,
        "materials_shared": db_interaction.materials_shared,
        "created_at": db_interaction.created_at,
        "updated_at": db_interaction.updated_at,
    }

    detected = _extract_detected_fields(extracted)
    state["chat_reply"] = (
        "Interaction logged successfully. "
        f"Detected: {', '.join(detected) if detected else 'None'}."
    )
    state["database_status"] = "success"
    state["final_response"] = "log_interaction_tool complete"
    return state

