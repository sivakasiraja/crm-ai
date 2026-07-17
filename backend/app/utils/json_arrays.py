from __future__ import annotations

import json
from typing import Any


def safe_str(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def normalize_json_array_value(value: Any) -> list[str] | None:
    """Normalize JSON-array-ish extraction for DB JSONB list[str] fields.

    Handles multiple LLM extraction shapes:
    - None
    - literal "null" (string)
    - list values like ["a", "b"] (or ["null"])
    - JSON-array encoded as a string like '["new oncology treatment guidelines"]'

    Output is either:
    - list[str]
    - None
    """

    if value is None:
        return None

    # Direct literal "null"
    if isinstance(value, str) and value.strip().lower() == "null":
        return None

    s: str | None = None
    if isinstance(value, str):
        s = value.strip()

        # JSON-array encoded as a string: '["a", "b"]'
        if s.startswith("[") and s.endswith("]"):
            try:
                parsed = json.loads(s)
                if isinstance(parsed, list):
                    cleaned: list[str] = []
                    for item in parsed:
                        if item is None:
                            continue
                        if isinstance(item, str) and item.strip().lower() == "null":
                            continue
                        si = safe_str(item)
                        if si:
                            cleaned.append(si)
                    return cleaned if cleaned else None
            except Exception:
                # Fall through to scalar normalization below.
                pass

    # Wrapped case: ["null"] or ["null", ...]
    if isinstance(value, list):
        cleaned: list[str] = []
        for item in value:
            if item is None:
                continue
            if isinstance(item, str) and item.strip().lower() == "null":
                continue
            si = safe_str(item)
            if si:
                cleaned.append(si)
        return cleaned if cleaned else None

    # Scalar fallback -> wrap as array (unless it is "null")
    if s is None:
        s = safe_str(value)
    if s is None:
        return None
    if s.strip().lower() == "null":
        return None

    return [s]


def ensure_array_list(value: Any) -> list[str] | None:
    """Normalize DB JSONB shapes / legacy scalars into list[str] or None."""

    if value is None:
        return None
    if isinstance(value, list):
        return [x for x in (safe_str(x) for x in value) if x]

    s = safe_str(value)
    return [s] if s else None

