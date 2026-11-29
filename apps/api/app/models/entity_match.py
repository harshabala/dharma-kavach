from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.database import Base


class EntityMatch(Base):
    """A stored match decision. A merge keeps this row so it can be explained and reversed."""

    __tablename__ = "entity_matches"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    investigation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("investigations.id", ondelete="CASCADE"), nullable=True, index=True
    )
    entity_a_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    entity_b_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    entity_a_name: Mapped[str] = mapped_column(String(512), nullable=False)
    entity_b_name: Mapped[str] = mapped_column(String(512), nullable=False)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    method: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    features: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False, default="merged")
    reviewer: Mapped[str | None] = mapped_column(String(128), nullable=True)
    evidence: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
