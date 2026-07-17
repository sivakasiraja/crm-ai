from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class HCP(Base):
    __tablename__ = "hcps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    specialty: Mapped[str | None] = mapped_column(String(255), nullable=True)
    hospital: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)

    interactions: Mapped[list[Interaction]] = relationship(
        back_populates="hcp", cascade="all, delete-orphan"
    )


class Interaction(Base):
    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    hcp_id: Mapped[int] = mapped_column(ForeignKey("hcps.id", ondelete="CASCADE"), nullable=False)
    hcp: Mapped[HCP] = relationship(back_populates="interactions")

    interaction_type: Mapped[str] = mapped_column(String(50), nullable=False)

    date: Mapped[str | None] = mapped_column(String(20), nullable=True)
    time: Mapped[str | None] = mapped_column(String(20), nullable=True)

    attendees: Mapped[list[str] | None] = mapped_column(JSONB(none_as_null=True), nullable=True)
    topics: Mapped[list[str] | None] = mapped_column(JSONB(none_as_null=True), nullable=True)


    sentiment: Mapped[str | None] = mapped_column(String(20), nullable=True)  # Positive/Neutral/Negative

    outcome: Mapped[str | None] = mapped_column(Text, nullable=True)
    followup: Mapped[str | None] = mapped_column(Text, nullable=True)

    materials_shared: Mapped[list[str] | None] = mapped_column(JSONB(none_as_null=True), nullable=True)


    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    materials: Mapped[list[Material]] = relationship(
        back_populates="interaction", cascade="all, delete-orphan"
    )
    samples: Mapped[list[Sample]] = relationship(
        back_populates="interaction", cascade="all, delete-orphan"
    )
    followup_suggestions: Mapped[list[FollowupSuggestion]] = relationship(
        back_populates="interaction", cascade="all, delete-orphan"
    )


class Material(Base):
    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    interaction_id: Mapped[int] = mapped_column(
        ForeignKey("interactions.id", ondelete="CASCADE"), nullable=False
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)

    interaction: Mapped[Interaction] = relationship(back_populates="materials")


class Sample(Base):
    __tablename__ = "samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    interaction_id: Mapped[int] = mapped_column(
        ForeignKey("interactions.id", ondelete="CASCADE"), nullable=False
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)

    interaction: Mapped[Interaction] = relationship(back_populates="samples")


class FollowupSuggestion(Base):
    __tablename__ = "followup_suggestions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    interaction_id: Mapped[int] = mapped_column(
        ForeignKey("interactions.id", ondelete="CASCADE"), nullable=False
    )

    text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")

    interaction: Mapped[Interaction] = relationship(back_populates="followup_suggestions")

