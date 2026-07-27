"""SMS notifications via Twilio, with demo console fallback."""

from __future__ import annotations

import logging

from app.config import get_settings

logger = logging.getLogger(__name__)


def send_caregiver_sms(*, to_phone: str, body: str) -> tuple[str, str]:
    """Returns (status, sid_or_note)."""
    settings = get_settings()
    if not settings.twilio_enabled:
        logger.info("DEMO SMS → %s | %s", to_phone, body)
        return "demo_sent", "demo-sms"

    try:
        from twilio.rest import Client

        client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        msg = client.messages.create(
            body=body,
            from_=settings.twilio_from_number,
            to=to_phone,
        )
        return "sent", msg.sid
    except Exception as exc:
        logger.exception("Twilio send failed")
        return "failed", str(exc)
