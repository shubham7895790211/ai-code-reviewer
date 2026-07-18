"""
ORM models — these define the actual database tables.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class ReviewHistory(Base):
    __tablename__ = "review_history"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    language: Mapped[str] = mapped_column(String, index=True)
    code: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    overall_quality_score: Mapped[int] = mapped_column(Integer)
    # Full structured review (issues, complexity, refactors, notes) stored as JSON
    # so we don't need a separate table per nested list - simplest option for v1.
    review_json: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    # Will be populated once auth (Phase 2) is added; nullable for now.
    user_id: Mapped[str] = mapped_column(String, nullable=True, index=True)
