import asyncio

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session, joinedload

from app.database import SessionLocal, get_db
from app.models import CheckIn, Senior
from app.schemas import ChatTurnRequest, ChatTurnResponse, CheckInOut, DemoScenarioRequest
from app.services.checkin import append_senior_message, run_demo_scenario, start_checkin
from app.services.events import bus

router = APIRouter(tags=["checkins"])


@router.post("/seniors/{senior_id}/checkins/start", response_model=CheckInOut)
async def start(senior_id: int, db: Session = Depends(get_db)) -> CheckIn:
    senior = db.query(Senior).filter(Senior.id == senior_id).first()
    if not senior:
        raise HTTPException(404, "Senior not found")
    return await start_checkin(db, senior)


@router.post("/checkins/chat", response_model=ChatTurnResponse)
async def chat(body: ChatTurnRequest, db: Session = Depends(get_db)) -> ChatTurnResponse:
    checkin = db.query(CheckIn).filter(CheckIn.id == body.checkin_id).first()
    if not checkin:
        raise HTTPException(404, "Check-in not found")
    if checkin.status != "in_progress":
        raise HTTPException(400, "Check-in already completed")
    senior = db.query(Senior).options(joinedload(Senior.caregivers)).filter(Senior.id == checkin.senior_id).first()
    if not senior:
        raise HTTPException(404, "Senior not found")
    return await append_senior_message(db, checkin, senior, body.message)


@router.post("/demo/run")
async def demo_run(body: DemoScenarioRequest, db: Session = Depends(get_db)) -> dict:
    senior_id = body.senior_id or 1
    senior = (
        db.query(Senior)
        .options(joinedload(Senior.caregivers))
        .filter(Senior.id == senior_id)
        .first()
    )
    if not senior:
        raise HTTPException(404, "Senior not found — seed the database first")

    checkin, report, alert = await run_demo_scenario(db, senior, body.scenario)
    return {
        "checkin": CheckInOut.model_validate(checkin).model_dump(mode="json"),
        "risk_report": report.model_dump(mode="json"),
        "alert": alert.model_dump(mode="json") if alert else None,
        "principle": "the LLM perceives, hard rules decide, humans act",
    }


@router.websocket("/ws/{senior_id}")
async def websocket_feed(websocket: WebSocket, senior_id: int) -> None:
    await websocket.accept()
    q = bus.subscribe(senior_id)
    try:
        await websocket.send_json({"type": "connected", "senior_id": senior_id})
        while True:
            try:
                event = await asyncio.wait_for(q.get(), timeout=20.0)
                await websocket.send_json(event)
            except TimeoutError:
                await websocket.send_json({"type": "ping"})
            # Drain any client messages (acks) without blocking the feed
            try:
                _ = await asyncio.wait_for(websocket.receive_text(), timeout=0.01)
            except TimeoutError:
                pass
    except WebSocketDisconnect:
        pass
    finally:
        bus.unsubscribe(senior_id, q)
