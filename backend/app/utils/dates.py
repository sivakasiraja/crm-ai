from __future__ import annotations

from datetime import date, datetime, timedelta, UTC
from typing import Any


def _safe_str(v: Any) -> str | None:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _parse_iso_date(value: str) -> str | None:
    """If value already looks like YYYY-MM-DD, return it as-is."""
    v = _safe_str(value)
    if not v:
        return None
    try:
        d = date.fromisoformat(v)
        return d.isoformat()
    except Exception:
        return None


def resolve_relative_date(value: Any, *, today: date | None = None) -> str | None:
    """Resolve common relative date phrases into YYYY-MM-DD.

    Designed as a defensive backstop for LLM outputs.
    - If value is already an ISO date, it is returned unchanged.
    - If value is unrecognized, None is returned (caller decides fallback).
    """

    v = _safe_str(value)
    if not v:
        return None

    if today is None:
        today = datetime.now(UTC).date()

    iso = _parse_iso_date(v)
    if iso:
        return iso

    s = v.lower().strip()

    # Simple keywords
    if s == "today":
        return today.isoformat()
    if s == "yesterday":
        return (today - timedelta(days=1)).isoformat()
    if s == "tomorrow":
        return (today + timedelta(days=1)).isoformat()

    # next/last week (relative to today)
    if s == "last week":
        return (today - timedelta(days=7)).isoformat()
    if s == "next week":
        return (today + timedelta(days=7)).isoformat()

    # last/next <weekday>
    weekdays = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
    }

    parts = s.split()
    if len(parts) == 2 and parts[0] in {"last", "next"} and parts[1] in weekdays:
        direction, wd_name = parts
        target_wd = weekdays[wd_name]
        today_wd = today.weekday()

        if direction == "last":
            # walk backwards to the most recent target weekday
            delta = (today_wd - target_wd) % 7
            if delta == 0:
                delta = 7
            return (today - timedelta(days=delta)).isoformat()
        else:
            # walk forwards to the next target weekday
            delta = (target_wd - today_wd) % 7
            if delta == 0:
                delta = 7
            return (today + timedelta(days=delta)).isoformat()

    return None

