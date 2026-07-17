from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session
from sqlalchemy import select

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from app.settings import settings
from app.models import Interaction, FollowupSuggestion


def _safe_str(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _parse_json_array(raw: str) -> list[str]:
    # best-effort: prefer fenced array? (we just expect a JSON array)
    parsed = json.loads(raw)
    if not isinstance(parsed, list):
        raise ValueError("Expected JSON array")
    out: list[str] = []
    for item in parsed:
        s = _safe_str(item)
        if s:
            out.append(s)
    return out


def followup_recommendation_logic(state: Any, db: Session) -> Any:
    try:
        """Generate follow-ups after a successful log.

        Expects:
        - state.active_interaction_id set by log_interaction_tool
        - DB row exists
        Updates:
        - state.recommendations (strings)
        - inserts FollowupSuggestion rows (pending)
        """
        print("FOLLOWUP TOOL -> state keys:", list(state.keys()))
        print("FOLLOWUP TOOL -> active_interaction_id:", state.get("active_interaction_id"))
        print("=" * 60)
        print("FOLLOWUP TOOL")
        print("State keys:", list(state.keys()))
        print("State:", state)
        print("=" * 60)

        interaction_id = state.get("active_interaction_id")
        print("FOLLOWUP TOOL")
        print("active_interaction_id =", interaction_id)

        if not interaction_id:
            state["database_status"] = "partial"
            state["chat_reply"] = "Interaction logged, but no active interaction id available for follow-ups."
            return state

        if not settings.GROQ_API_KEY:
            state["database_status"] = "error"
            state["chat_reply"] = "Cannot suggest follow-ups: missing GROQ_API_KEY."
            return state

        interaction = db.scalar(select(Interaction).where(Interaction.id == int(interaction_id)))
        if not interaction:
            state["database_status"] = "error"
            state["chat_reply"] = "Cannot suggest follow-ups: interaction not found."
            return state

        sentiment = _safe_str(interaction.sentiment)
        topics = _safe_str(interaction.topics)
        outcome = _safe_str(interaction.outcome)

        prompt = (
            "Given this HCP interaction for a pharma rep, suggest 2-4 concrete next actions.\n"
            "Return a JSON array of short action strings only. No markdown.\\n\n"
            f"Sentiment: {sentiment or 'N/A'}\n"
            f"Topics: {topics or 'N/A'}\n"
            f"Outcome: {outcome or 'N/A'}\n"
        )

        # Use configured Groq model (no hardcoding). If missing, fall back to a sensible default.
        groq_model = getattr(settings, "GROQ_MODEL", None)
        if not groq_model:
            print("WARN: settings.GROQ_MODEL is not configured; falling back to 'llama-3.3-70b-versatile'")
            groq_model = "llama-3.3-70b-versatile"

        groq = ChatGroq(api_key=settings.GROQ_API_KEY, model=groq_model, temperature=0)
        messages = [
            SystemMessage(content="You are a helpful pharma sales assistant."),
            HumanMessage(content=prompt),
        ]
        print("Calling Groq...")
        try:
            response = groq.invoke(messages)
            print("Groq response:", response)
            content = getattr(response, "content", None) or str(response)
        except Exception as e:
            # Non-fatal: follow-up generation should not crash the backend.
            print("ERROR: Groq invoke failed in followup_recommendation_logic:", repr(e))
            state["database_status"] = "unavailable"
            state["chat_reply"] = "Follow-up recommendations are unavailable right now."
            state["recommendations"] = []
            state["final_response"] = "followup_recommendation_tool groq unavailable"
            return state


        suggestions: list[str]
        try:
            suggestions = _parse_json_array(content)
        except Exception:
            # last-resort: attempt to extract first '[' ... ']' substring
            start = content.find("[")
            end = content.rfind("]")
            if start != -1 and end != -1 and end > start:
                suggestions = _parse_json_array(content[start : end + 1])
            else:
                suggestions = []

        # insert into FollowupSuggestion
        pending_rows: list[FollowupSuggestion] = []
        for s in suggestions[:4]:
            pending_rows.append(
                FollowupSuggestion(interaction_id=interaction.id, text=s, status="pending")
            )

        try:
            for row in pending_rows:
                db.add(row)
            db.commit()
        except Exception as e:
            db.rollback()
            state["database_status"] = "error"
            state["chat_reply"] = f"Follow-up generation failed: {e}"
            return state

        state["recommendations"] = [r.text for r in pending_rows]
        # keep chat_reply from log, but update final_response
        state["final_response"] = "followup_recommendation_tool complete"
        return state

    except Exception as e:
        # Non-fatal: never crash the backend due to Groq/tool failures.
        print("ERROR: followup_recommendation_logic failed:", repr(e))
        state["database_status"] = "unavailable"
        state["chat_reply"] = "Follow-up recommendations are unavailable right now."
        state["recommendations"] = []
        state["final_response"] = "followup_recommendation_tool unavailable"
        return state

