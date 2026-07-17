from __future__ import annotations

from typing import TypedDict

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from fastapi import Depends

from app.models import FollowupSuggestion, Interaction
from app.schemas.interaction import InteractionOut


router = APIRouter(prefix="/api", tags=["followups"])


class AcceptRequest(TypedDict):
    suggestion_id: int


@router.post("/followups/{suggestion_id}/accept")
def accept_followup(suggestion_id: int, db: Session = Depends(get_db)):
    # NOTE: app.database.get_db yields a Session; FastAPI Depends is not used here
    # to keep this endpoint simple. If db is not a Session, fail fast.
    if db is None:
        raise RuntimeError("DB session not provided")

    suggestion = db.scalar(
        select(FollowupSuggestion).where(FollowupSuggestion.id == suggestion_id)
    )
    if not suggestion:
        raise HTTPException(status_code=404, detail="Follow-up suggestion not found")

    interaction = db.scalar(
        select(Interaction).where(Interaction.id == suggestion.interaction_id)
    )
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    # Append followup text (don't overwrite)
    suggestion_text = suggestion.text.strip()

    existing = interaction.followup or ""
    existing = existing.strip()

    if existing:
        # avoid duplicate appends
        if suggestion_text not in existing:
            interaction.followup = existing + "\n" + suggestion_text
    else:
        interaction.followup = suggestion_text

    suggestion.status = "accepted"

    db.add(interaction)
    db.add(suggestion)
    db.commit()
    db.refresh(interaction)

    # FastAPI response model relies on interaction->hcp relation; ensure it's present
    return interaction

