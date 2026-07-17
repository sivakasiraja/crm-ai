from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from app.agents.graph import run_agent

router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    message: str | None = None
    user_message: str | None = None
    active_interaction_id: int | None = None


def _flatten_interaction(interaction: dict[str, Any]) -> dict[str, Any]:
    if not interaction:
        return {}

    out: dict[str, Any] = {}

    # Prefer nested hcp info if present
    hcp = interaction.get("hcp")
    if isinstance(hcp, dict):
        out["hcp_id"] = hcp.get("id")
        out["hcp_name"] = hcp.get("name")
        out["specialty"] = hcp.get("specialty")
        out["hospital"] = hcp.get("hospital")
        out["city"] = hcp.get("city")

    # Interaction fields
    for k in [
        "id",
        "interaction_type",
        "date",
        "time",
        "attendees",
        "topics",
        "sentiment",
        "outcome",
        "followup",
        "materials_shared",
        "samples_distributed",
        "created_at",
        "updated_at",
    ]:
        if k in interaction:
            out[k] = interaction.get(k)

    return out


@router.post("/chat")
def chat(payload: ChatRequest):
    print("=" * 80)
    print("CHAT ENDPOINT")
    print("Incoming payload:", payload.model_dump())

    message = payload.message

    # Backward compatibility
    if not message or not message.strip():
        message = payload.user_message

    if not message or not message.strip():
        return {
            "chat": "Missing message.",
            "form": {},
        }

    print("Resolved message:", message)

    print("Calling run_agent()")
    state = run_agent(
        message.strip(),
        payload.active_interaction_id,
    )
    print("run_agent() returned")
    print(state)

    form = _flatten_interaction(state.get("interaction") or {})
    # Real follow-ups are produced by followup_recommendation_tool into state.recommendations
    form["suggested_followups"] = state.get("recommendations") or []

    # Message shown to the user: prefer chat_reply (set by tools).
    # final_response is a tool-status string like "... complete".
    chat_message = state.get("chat_reply") or state.get("final_response") or ""

    response = {
        "chat": chat_message,
        "form": form,
    }

    print("Returning response:")
    print(response)
    print("=" * 80)

    return response

