from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

RiskLevel = Literal["low", "moderate", "high", "critical", "unknown"]
AlertSeverity = Literal["info", "moderate", "high", "critical"]


class CaregiverOut(BaseModel):
    id: int
    name: str
    phone: str
    email: str
    relationship_label: str
    is_primary: bool
    notify_sms: bool

    model_config = {"from_attributes": True}


class SeniorOut(BaseModel):
    id: int
    name: str
    preferred_name: str
    phone: str
    timezone: str
    check_in_hour: int
    continuity_notes: str
    medications: list[Any]
    conditions: list[Any]
    caregivers: list[CaregiverOut] = []

    model_config = {"from_attributes": True}


class TranscriptTurn(BaseModel):
    role: Literal["rosie", "senior", "system"]
    text: str
    ts: datetime | None = None


class PerceptionSignals(BaseModel):
    """What the LLM perceives — never decides alone."""

    mood: str = "neutral"
    pain_mentioned: bool = False
    fall_mentioned: bool = False
    medication_missed: bool = False
    loneliness: bool = False
    confusion: bool = False
    distress: bool = False
    refused_help: bool = False
    topics: list[str] = Field(default_factory=list)
    notable_quotes: list[str] = Field(default_factory=list)
    continuity_to_remember: str = ""
    summary: str = ""


class RiskFactor(BaseModel):
    code: str
    label: str
    weight: float
    evidence: str


class RiskReport(BaseModel):
    """AI-to-app contract. Hard rules consume perception + fire decisions."""

    schema_version: str = "1.0"
    checkin_id: int
    senior_id: int
    risk_level: RiskLevel
    risk_score: float = Field(ge=0, le=100)
    perception: PerceptionSignals
    factors: list[RiskFactor] = Field(default_factory=list)
    rules_fired: list[str] = Field(default_factory=list)
    recommended_action: Literal[
        "none",
        "log_only",
        "notify_caregiver",
        "urgent_call",
        "emergency",
    ] = "none"
    caregiver_message: str = ""
    human_must_act: bool = False
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class CheckInOut(BaseModel):
    id: int
    senior_id: int
    started_at: datetime
    ended_at: datetime | None
    status: str
    transcript: list[Any]
    summary: str
    mood: str
    risk_level: str
    risk_report: dict[str, Any]
    continuity_extracted: str

    model_config = {"from_attributes": True}


class AlertOut(BaseModel):
    id: int
    senior_id: int
    checkin_id: int | None
    severity: str
    title: str
    body: str
    reason_codes: list[Any]
    sms_status: str
    sms_sid: str
    acknowledged: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class DashboardSnapshot(BaseModel):
    senior: SeniorOut
    latest_checkin: CheckInOut | None
    open_alerts: list[AlertOut]
    recent_checkins: list[CheckInOut]
    system: dict[str, Any]


class DemoScenarioRequest(BaseModel):
    scenario: Literal["healthy", "lonely", "fall", "missed_meds", "confused"] = "fall"
    senior_id: int | None = None


class ChatTurnRequest(BaseModel):
    checkin_id: int
    message: str


class ChatTurnResponse(BaseModel):
    reply: str
    checkin: CheckInOut
    finished: bool = False
    risk_report: RiskReport | None = None
    alert: AlertOut | None = None
