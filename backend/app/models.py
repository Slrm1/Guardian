from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Senior(Base):
    __tablename__ = "seniors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    preferred_name: Mapped[str] = mapped_column(String(80), nullable=False)
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="America/New_York")
    check_in_hour: Mapped[int] = mapped_column(Integer, default=9)
    continuity_notes: Mapped[str] = mapped_column(Text, default="")
    medications: Mapped[list] = mapped_column(JSON, default=list)
    conditions: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    caregivers: Mapped[list["Caregiver"]] = relationship(back_populates="senior")
    checkins: Mapped[list["CheckIn"]] = relationship(back_populates="senior")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="senior")


class Caregiver(Base):
    __tablename__ = "caregivers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    senior_id: Mapped[int] = mapped_column(ForeignKey("seniors.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    email: Mapped[str] = mapped_column(String(180), default="")
    relationship_label: Mapped[str] = mapped_column(String(80), default="family")
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_sms: Mapped[bool] = mapped_column(Boolean, default=True)

    senior: Mapped["Senior"] = relationship(back_populates="caregivers")


class CheckIn(Base):
    __tablename__ = "checkins"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    senior_id: Mapped[int] = mapped_column(ForeignKey("seniors.id"), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="in_progress")
    transcript: Mapped[list] = mapped_column(JSON, default=list)
    summary: Mapped[str] = mapped_column(Text, default="")
    mood: Mapped[str] = mapped_column(String(40), default="")
    risk_level: Mapped[str] = mapped_column(String(20), default="unknown")
    risk_report: Mapped[dict] = mapped_column(JSON, default=dict)
    continuity_extracted: Mapped[str] = mapped_column(Text, default="")

    senior: Mapped["Senior"] = relationship(back_populates="checkins")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="checkin")


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    senior_id: Mapped[int] = mapped_column(ForeignKey("seniors.id"), nullable=False)
    checkin_id: Mapped[int | None] = mapped_column(ForeignKey("checkins.id"), nullable=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    reason_codes: Mapped[list] = mapped_column(JSON, default=list)
    sms_status: Mapped[str] = mapped_column(String(40), default="pending")
    sms_sid: Mapped[str] = mapped_column(String(80), default="")
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    senior: Mapped["Senior"] = relationship(back_populates="alerts")
    checkin: Mapped["CheckIn | None"] = relationship(back_populates="alerts")


class RiskEvent(Base):
    """Audit log of rule evaluations — hard rules decide."""

    __tablename__ = "risk_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    checkin_id: Mapped[int] = mapped_column(ForeignKey("checkins.id"), nullable=False)
    rule_id: Mapped[str] = mapped_column(String(80), nullable=False)
    fired: Mapped[bool] = mapped_column(Boolean, default=False)
    score_delta: Mapped[float] = mapped_column(Float, default=0.0)
    detail: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
