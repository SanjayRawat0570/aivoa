"""ORM models for the HCP CRM module."""
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from .database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class HCP(Base):
    """A Healthcare Professional a field rep interacts with."""

    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False, index=True)
    specialty = Column(String(120), nullable=True)
    institution = Column(String(200), nullable=True)
    email = Column(String(160), nullable=True)
    segment = Column(String(60), nullable=True)  # e.g. "High prescriber"
    created_at = Column(DateTime, default=_utcnow)

    interactions = relationship(
        "Interaction", back_populates="hcp", cascade="all, delete-orphan"
    )
    followups = relationship(
        "FollowUp", back_populates="hcp", cascade="all, delete-orphan"
    )


class Interaction(Base):
    """A single logged touchpoint with an HCP."""

    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=False, index=True)

    interaction_type = Column(String(60), nullable=False)  # Meeting, Call, Visit...
    channel = Column(String(60), nullable=True)  # In-person, Phone, Video...
    interaction_date = Column(DateTime, default=_utcnow)
    interaction_time = Column(String(20), nullable=True)  # "19:36"

    # Structured form fields (shown on the Log Interaction screen)
    attendees = Column(Text, nullable=True)
    topics_discussed = Column(Text, nullable=True)
    materials_shared = Column(Text, nullable=True)
    samples_distributed = Column(Text, nullable=True)
    outcomes = Column(Text, nullable=True)
    follow_up_actions = Column(Text, nullable=True)

    # Raw rep notes (from form or chat)
    notes = Column(Text, nullable=True)

    # LLM-derived fields
    summary = Column(Text, nullable=True)
    sentiment = Column(String(40), nullable=True)  # Positive / Neutral / Negative
    products_discussed = Column(Text, nullable=True)  # comma-separated
    key_topics = Column(Text, nullable=True)  # comma-separated
    follow_up_required = Column(Boolean, default=False)
    follow_up_notes = Column(Text, nullable=True)

    source = Column(String(20), default="form")  # "form" or "chat"
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    hcp = relationship("HCP", back_populates="interactions")


class FollowUp(Base):
    """A scheduled follow-up action tied to an HCP / interaction."""

    __tablename__ = "followups"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=False, index=True)
    interaction_id = Column(Integer, ForeignKey("interactions.id"), nullable=True)

    due_date = Column(DateTime, nullable=True)
    action = Column(Text, nullable=False)
    status = Column(String(30), default="open")  # open / done
    created_at = Column(DateTime, default=_utcnow)

    hcp = relationship("HCP", back_populates="followups")
