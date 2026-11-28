from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from .user import utcnow


class IntelEvent(Base):
    """One sighting of a scam (a scan or a report). Stores a fingerprint, never the message text."""
    __tablename__ = "intel_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(10))            # scan | report
    kind: Mapped[str] = mapped_column(String(10))              # message | url | apk | report
    campaign_id: Mapped[str | None] = mapped_column(String(12), index=True, nullable=True)
    signature: Mapped[list | None] = mapped_column(JSON, nullable=True)
    skeleton: Mapped[str] = mapped_column(String(200), default="")
    category: Mapped[str] = mapped_column(String(50), default="")
    risk_score: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class IntelIdentifier(Base):
    """A scammer identifier (phone, UPI ID, domain, APK hash): hashed for matching, masked for display."""
    __tablename__ = "intel_identifiers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("intel_events.id", ondelete="CASCADE"), index=True)
    type: Mapped[str] = mapped_column(String(10))
    value_hash: Mapped[str] = mapped_column(String(64), index=True)
    value_masked: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
