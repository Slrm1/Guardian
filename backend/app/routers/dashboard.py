from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Alert, CheckIn, Senior
from app.schemas import AlertOut, CheckInOut, DashboardSnapshot, SeniorOut
from app.config import get_settings

router = APIRouter(tags=["dashboard"])


@router.get("/health")
def health() -> dict:
    settings = get_settings()
    return {
        "ok": True,
        "app": settings.app_name,
        "demo_mode": settings.demo_mode,
        "openai": settings.openai_enabled,
        "twilio": settings.twilio_enabled,
        "principle": "the LLM perceives, hard rules decide, humans act",
    }


@router.get("/seniors", response_model=list[SeniorOut])
def list_seniors(db: Session = Depends(get_db)) -> list[Senior]:
    return db.query(Senior).options(joinedload(Senior.caregivers)).all()


@router.get("/seniors/{senior_id}", response_model=SeniorOut)
def get_senior(senior_id: int, db: Session = Depends(get_db)) -> Senior:
    senior = (
        db.query(Senior)
        .options(joinedload(Senior.caregivers))
        .filter(Senior.id == senior_id)
        .first()
    )
    if not senior:
        raise HTTPException(404, "Senior not found")
    return senior


@router.get("/seniors/{senior_id}/dashboard", response_model=DashboardSnapshot)
def dashboard(senior_id: int, db: Session = Depends(get_db)) -> DashboardSnapshot:
    senior = (
        db.query(Senior)
        .options(joinedload(Senior.caregivers))
        .filter(Senior.id == senior_id)
        .first()
    )
    if not senior:
        raise HTTPException(404, "Senior not found")

    checkins = (
        db.query(CheckIn)
        .filter(CheckIn.senior_id == senior_id)
        .order_by(CheckIn.started_at.desc())
        .limit(10)
        .all()
    )
    alerts = (
        db.query(Alert)
        .filter(Alert.senior_id == senior_id, Alert.acknowledged.is_(False))
        .order_by(Alert.created_at.desc())
        .all()
    )
    settings = get_settings()
    return DashboardSnapshot(
        senior=SeniorOut.model_validate(senior),
        latest_checkin=CheckInOut.model_validate(checkins[0]) if checkins else None,
        open_alerts=[AlertOut.model_validate(a) for a in alerts],
        recent_checkins=[CheckInOut.model_validate(c) for c in checkins],
        system={
            "openai": settings.openai_enabled,
            "twilio": settings.twilio_enabled,
            "demo_mode": settings.demo_mode,
            "principle": "the LLM perceives, hard rules decide, humans act",
        },
    )


@router.get("/seniors/{senior_id}/checkins", response_model=list[CheckInOut])
def list_checkins(senior_id: int, db: Session = Depends(get_db)) -> list[CheckIn]:
    return (
        db.query(CheckIn)
        .filter(CheckIn.senior_id == senior_id)
        .order_by(CheckIn.started_at.desc())
        .all()
    )


@router.get("/seniors/{senior_id}/alerts", response_model=list[AlertOut])
def list_alerts(senior_id: int, db: Session = Depends(get_db)) -> list[Alert]:
    return (
        db.query(Alert)
        .filter(Alert.senior_id == senior_id)
        .order_by(Alert.created_at.desc())
        .all()
    )


@router.post("/alerts/{alert_id}/ack", response_model=AlertOut)
def ack_alert(alert_id: int, db: Session = Depends(get_db)) -> Alert:
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(404, "Alert not found")
    alert.acknowledged = True
    db.commit()
    db.refresh(alert)
    return alert
