"""SQLAlchemy ORM models — flows and alerts (Phase 3). See
docs/system_specification.md section 5 for the full planned schema
(incident_reports is added in Phase 6)."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, Text

DESTINATION_PORT_FEATURE = "Destination Port"
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.api.db.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Flow(Base):
    __tablename__ = "flows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    features_json: Mapped[str] = mapped_column(Text)
    destination_port: Mapped[int] = mapped_column(Integer, default=0)
    predicted_label: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    alert: Mapped["Alert | None"] = relationship(back_populates="flow", uselist=False)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    flow_id: Mapped[int] = mapped_column(ForeignKey("flows.id"))
    predicted_label: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    flow: Mapped["Flow"] = relationship(back_populates="alert")
    incident_report: Mapped["IncidentReport | None"] = relationship(
        back_populates="alert", uselist=False
    )


class IncidentReport(Base):
    """One row per alert — generated lazily on first GET
    /alerts/{id}/report request, then cached (see src/agent/triage.py).
    Phase 6."""

    __tablename__ = "incident_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    alert_id: Mapped[int] = mapped_column(ForeignKey("alerts.id"), unique=True)
    severity: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    recommended_action: Mapped[str] = mapped_column(Text)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    alert: Mapped["Alert"] = relationship(back_populates="incident_report")
