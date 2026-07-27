"""Check-in orchestration: Rosie turns → perception → hard rules → SMS."""

from __future__ import annotations

import asyncio
from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Alert, CheckIn, RiskEvent, Senior
from app.prompts.rosie import DEMO_SCRIPTS
from app.schemas import ChatTurnResponse, CheckInOut, RiskReport
from app.services.events import bus
from app.services.llm import perceive_transcript, rosie_reply
from app.services.risk_engine import build_risk_report
from app.services.sms import send_caregiver_sms


def _serialize_checkin(c: CheckIn) -> CheckInOut:
    return CheckInOut.model_validate(c)


async def start_checkin(db: Session, senior: Senior) -> CheckIn:
    checkin = CheckIn(senior_id=senior.id, status="in_progress", transcript=[])
    db.add(checkin)
    db.commit()
    db.refresh(checkin)

    opening = await rosie_reply(
        preferred_name=senior.preferred_name,
        continuity_notes=senior.continuity_notes,
        medications=senior.medications or [],
        transcript=[],
    )
    transcript = [{"role": "rosie", "text": opening, "ts": datetime.utcnow().isoformat()}]
    checkin.transcript = transcript
    db.commit()
    db.refresh(checkin)

    await bus.publish(
        senior.id,
        {"type": "checkin_started", "checkin": _serialize_checkin(checkin).model_dump(mode="json")},
    )
    return checkin


async def append_senior_message(db: Session, checkin: CheckIn, senior: Senior, message: str) -> ChatTurnResponse:
    transcript = list(checkin.transcript or [])
    transcript.append({"role": "senior", "text": message, "ts": datetime.utcnow().isoformat()})

    reply = await rosie_reply(
        preferred_name=senior.preferred_name,
        continuity_notes=senior.continuity_notes,
        medications=senior.medications or [],
        transcript=transcript,
    )
    transcript.append({"role": "rosie", "text": reply, "ts": datetime.utcnow().isoformat()})
    checkin.transcript = transcript
    db.commit()
    db.refresh(checkin)

    finished = _should_finish(transcript)
    risk_report = None
    alert = None
    if finished:
        risk_report, alert = await finalize_checkin(db, checkin, senior)
        return ChatTurnResponse(
            reply=reply,
            checkin=_serialize_checkin(checkin),
            finished=True,
            risk_report=risk_report,
            alert=alert,
        )

    await bus.publish(
        senior.id,
        {"type": "transcript_update", "checkin": _serialize_checkin(checkin).model_dump(mode="json")},
    )
    return ChatTurnResponse(reply=reply, checkin=_serialize_checkin(checkin), finished=False)


def _should_finish(transcript: list[dict]) -> bool:
    if len(transcript) >= 10:
        return True
    last_rosie = next((t for t in reversed(transcript) if t.get("role") == "rosie"), None)
    if not last_rosie:
        return False
    text = last_rosie.get("text", "").lower()
    return any(p in text for p in ("bye for now", "talk tomorrow", "call again tomorrow", "contacting your family"))


async def finalize_checkin(db: Session, checkin: CheckIn, senior: Senior) -> tuple[RiskReport, object | None]:
    perception = await perceive_transcript(checkin.transcript or [], senior.preferred_name)
    report = build_risk_report(
        checkin_id=checkin.id,
        senior_id=senior.id,
        senior_name=senior.preferred_name,
        perception=perception,
        transcript=checkin.transcript or [],
    )

    checkin.status = "completed"
    checkin.ended_at = datetime.utcnow()
    checkin.summary = perception.summary
    checkin.mood = perception.mood
    checkin.risk_level = report.risk_level
    checkin.risk_report = report.model_dump(mode="json")
    checkin.continuity_extracted = perception.continuity_to_remember
    if perception.continuity_to_remember:
        senior.continuity_notes = perception.continuity_to_remember

    for factor in report.factors:
        db.add(
            RiskEvent(
                checkin_id=checkin.id,
                rule_id=factor.code,
                fired=True,
                score_delta=factor.weight,
                detail=factor.evidence,
            )
        )

    alert_out = None
    if report.human_must_act:
        alert = Alert(
            senior_id=senior.id,
            checkin_id=checkin.id,
            severity=report.risk_level if report.risk_level != "low" else "moderate",
            title=f"{report.risk_level.upper()} risk — {senior.preferred_name}",
            body=report.caregiver_message,
            reason_codes=report.rules_fired,
            sms_status="pending",
        )
        db.add(alert)
        db.flush()

        primary = next((c for c in senior.caregivers if c.is_primary and c.notify_sms), None)
        if primary is None and senior.caregivers:
            primary = senior.caregivers[0]
        if primary:
            status, sid = send_caregiver_sms(to_phone=primary.phone, body=report.caregiver_message)
            alert.sms_status = status
            alert.sms_sid = sid
        else:
            alert.sms_status = "no_caregiver"

        db.commit()
        db.refresh(alert)
        from app.schemas import AlertOut

        alert_out = AlertOut.model_validate(alert)
        await bus.publish(
            senior.id,
            {
                "type": "alert",
                "alert": alert_out.model_dump(mode="json"),
                "risk_report": report.model_dump(mode="json"),
            },
        )
    else:
        db.commit()

    db.refresh(checkin)
    await bus.publish(
        senior.id,
        {
            "type": "checkin_completed",
            "checkin": _serialize_checkin(checkin).model_dump(mode="json"),
            "risk_report": report.model_dump(mode="json"),
        },
    )
    return report, alert_out


async def run_demo_scenario(db: Session, senior: Senior, scenario: str) -> tuple[CheckIn, RiskReport, object | None]:
    script = DEMO_SCRIPTS.get(scenario) or DEMO_SCRIPTS["fall"]
    checkin = CheckIn(senior_id=senior.id, status="in_progress", transcript=[])
    db.add(checkin)
    db.commit()
    db.refresh(checkin)

    await bus.publish(
        senior.id,
        {"type": "demo_started", "scenario": scenario, "checkin_id": checkin.id},
    )

    transcript: list[dict] = []
    for turn in script:
        transcript.append({**turn, "ts": datetime.utcnow().isoformat()})
        checkin.transcript = list(transcript)
        db.commit()
        db.refresh(checkin)
        await bus.publish(
            senior.id,
            {
                "type": "transcript_update",
                "checkin": _serialize_checkin(checkin).model_dump(mode="json"),
                "scenario": scenario,
            },
        )
        # Pace turns so the live dashboard reads like a real call
        await asyncio.sleep(1.1)

    report, alert = await finalize_checkin(db, checkin, senior)
    db.refresh(checkin)
    return checkin, report, alert
