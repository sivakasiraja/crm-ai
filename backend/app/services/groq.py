from __future__ import annotations

import json
import os
import re
from typing import Any

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from app.settings import settings


_SYSTEM_PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "prompts",
    "system_prompt.txt",
)


def _load_system_prompt() -> str:
    with open(_SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read().strip()


_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)


def _extract_json_text(raw: str) -> str:
    # Prefer fenced JSON if present
    m = _CODE_FENCE_RE.search(raw)
    if m:
        return m.group(1).strip()

    # Otherwise take the raw content (best-effort)
    return raw.strip()


def _parse_json(raw: str) -> dict[str, Any]:
    parsed = json.loads(_extract_json_text(raw))
    if not isinstance(parsed, dict):
        raise ValueError("Parsed JSON is not an object")
    return parsed


def extract_interaction(user_message: str) -> dict[str, Any]:
    system_prompt = _load_system_prompt()

    if not settings.GROQ_API_KEY:

        # Allow module import/tests without env; extraction will fail with clear error.
        raise RuntimeError("Missing GROQ_API_KEY")

    # Pass API key explicitly (don't rely on ChatGroq env lookup)
    # langchain-groq versions may use `groq_api_key` or `api_key`.
    groq = ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model=settings.GROQ_MODEL,
        temperature=0,
    )


    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_message),
    ]

    response = groq.invoke(messages)
    content = getattr(response, "content", None) or str(response)

    try:
        return _parse_json(content)
    except Exception as e1:
        # Retry once with stricter reminder appended
        strict_reminder = "\n\nReturn ONLY valid JSON. No markdown, no explanations."
        messages_retry = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message + strict_reminder),
        ]
        response_retry = groq.invoke(messages_retry)
        content_retry = getattr(response_retry, "content", None) or str(response_retry)
        try:
            return _parse_json(content_retry)
        except Exception:
            # Re-raise the first parse error context with the final content preview
            raise ValueError(f"Failed to parse Groq JSON response. Preview: {content_retry[:300]}") from e1

