from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.db.session import Base


class CampaignPerformance(Base):
    __tablename__ = "campaign_performance"
    __table_args__ = (
        UniqueConstraint("event_date", "channel", "campaign", name="uq_campaign_daily"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    event_date: Mapped[date] = mapped_column(Date, index=True)
    channel: Mapped[str] = mapped_column(String(100), index=True)
    campaign: Mapped[str] = mapped_column(String(200), index=True)
    impressions: Mapped[int] = mapped_column(Integer)
    clicks: Mapped[int] = mapped_column(Integer)
    spend: Mapped[float] = mapped_column(Float)
    conversions: Mapped[int] = mapped_column(Integer)
    revenue: Mapped[float] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(100), default="upload")
    ingested_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class CustomerJourney(Base):
    __tablename__ = "customer_journeys"
    id: Mapped[int] = mapped_column(primary_key=True)
    external_journey_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    path: Mapped[list[str]] = mapped_column(JSON)
    converted: Mapped[bool] = mapped_column(Boolean)
    revenue: Mapped[float] = mapped_column(Float)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class ModelRun(Base):
    __tablename__ = "model_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    model_type: Mapped[str] = mapped_column(String(64), index=True)
    model_version: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(32), index=True)
    parameters: Mapped[dict] = mapped_column(JSON)
    metrics: Mapped[dict] = mapped_column(JSON)
    artifact_uri: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_hash: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(100), index=True)
    request_id: Mapped[str] = mapped_column(String(64), index=True)
    details: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
