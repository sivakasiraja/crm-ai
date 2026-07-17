from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db

from app.models import HCP, Interaction, Material, Sample
from app.schemas.interaction import (
    HCPOut,
    InteractionCreate,
    InteractionOut,
    InteractionUpdate,
)

router = APIRouter(prefix="/api", tags=["interaction"])


@router.post("/interaction", response_model=InteractionOut)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):

    if db is None:
        raise RuntimeError("DB session not provided")

    hcp = db.scalar(select(HCP).where(HCP.id == payload.hcp_id))
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")

    db_interaction = Interaction(
        hcp_id=payload.hcp_id,
        interaction_type=payload.interaction_type,
        date=payload.date,
        time=payload.time,
        attendees=payload.attendees,
        topics=payload.topics,
        sentiment=payload.sentiment,
        outcome=payload.outcome,
        followup=payload.followup,
        materials_shared=payload.materials_shared,
    )

    try:
        db.add(db_interaction)
        db.commit()
        db.refresh(db_interaction)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=422, detail="Invalid interaction payload")

    return db_interaction


@router.get("/interaction/{interaction_id}", response_model=InteractionOut)
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    if db is None:
        raise RuntimeError("DB session not provided")

    interaction = db.scalar(
        select(Interaction).where(Interaction.id == interaction_id)
    )
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@router.put("/interaction/{interaction_id}", response_model=InteractionOut)
def update_interaction(
    interaction_id: int, payload: InteractionUpdate, db: Session = Depends(get_db)
):
    if db is None:
        raise RuntimeError("DB session not provided")

    interaction = db.scalar(
        select(Interaction).where(Interaction.id == interaction_id)
    )
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(interaction, k, v)

    try:
        db.add(interaction)
        db.commit()
        db.refresh(interaction)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=422, detail="Invalid interaction update")

    return interaction


@router.delete("/interaction/{interaction_id}")
def delete_interaction(interaction_id: int, db: Session = Depends(get_db)):
    if db is None:
        raise RuntimeError("DB session not provided")

    interaction = db.scalar(
        select(Interaction).where(Interaction.id == interaction_id)
    )
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")

    db.delete(interaction)
    db.commit()
    return {"status": "deleted", "id": interaction_id}


@router.get("/hcp/search", response_model=list[HCPOut])
def search_hcp(q: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    if db is None:
        raise RuntimeError("DB session not provided")

    results = db.scalars(
        select(HCP).where(HCP.name.ilike(f"%{q}%")).order_by(HCP.name.asc()).limit(20)
    ).all()
    return results


@router.get("/materials")
def list_materials(db: Session = Depends(get_db)):
    if db is None:
        raise RuntimeError("DB session not provided")

    rows = db.scalars(select(Material).order_by(Material.id.asc())).all()
    return [{"id": r.id, "name": r.name, "interaction_id": r.interaction_id} for r in rows]


@router.get("/samples")
def list_samples(db: Session = Depends(get_db)):
    if db is None:
        raise RuntimeError("DB session not provided")

    rows = db.scalars(select(Sample).order_by(Sample.id.asc())).all()
    return [
        {"id": r.id, "name": r.name, "quantity": r.quantity, "interaction_id": r.interaction_id}
        for r in rows
    ]

