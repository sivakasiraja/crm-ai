from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


HCPOutStatus = Literal["positive", "neutral", "negative"]


class HCPOut(BaseModel):
    id: int
    name: str
    specialty: Optional[str] = None
    hospital: Optional[str] = None
    city: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class InteractionCreate(BaseModel):
    hcp_id: int
    interaction_type: str = Field(..., examples=["Meeting", "Call", "Email", "Conference"])
    date: Optional[str] = None  # ISO date string scaffolding
    time: Optional[str] = None  # HH:MM scaffolding
    attendees: Optional[str] = None
    topics: Optional[str] = None
    sentiment: Optional[HCPOutStatus] = None
    outcome: Optional[str] = None
    followup: Optional[str] = None
    materials_shared: Optional[str] = None


class InteractionUpdate(BaseModel):
    # All fields optional to support conversational patch updates
    hcp_id: Optional[int] = None
    interaction_type: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    attendees: Optional[str] = None
    topics: Optional[str] = None
    sentiment: Optional[HCPOutStatus] = None
    outcome: Optional[str] = None
    followup: Optional[str] = None
    materials_shared: Optional[str] = None


class InteractionOut(BaseModel):
    id: int
    hcp: HCPOut

    interaction_type: str
    date: Optional[str] = None
    time: Optional[str] = None

    attendees: Optional[str] = None
    topics: Optional[str] = None

    sentiment: Optional[HCPOutStatus] = None

    outcome: Optional[str] = None
    followup: Optional[str] = None
    materials_shared: Optional[str] = None

    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

