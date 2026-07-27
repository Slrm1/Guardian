"""LLM helpers with graceful offline fallback."""

from __future__ import annotations

import json
import logging

from app.config import get_settings
from app.prompts.risk_analyst import build_risk_analyst_messages
from app.prompts.rosie import build_rosie_messages
from app.schemas import PerceptionSignals
from app.services.risk_engine import heuristic_perception

logger = logging.getLogger(__name__)


def _offline_rosie_reply(
    *,
    preferred_name: str,
    continuity_notes: str,
    transcript: list[dict],
) -> str:
    if not transcript:
        detail = continuity_notes.split(".")[0] if continuity_notes else "your week"
        return (
            f"Morning, {preferred_name}! I've been thinking about {detail}. "
            "How are you feeling today?"
        )
    last = transcript[-1].get("text", "").lower()
    if any(w in last for w in ("fell", "slip", "hurt", "dizzy")):
        return "I'm glad you told me. Are you safe right now, and should I let your family know?"
    if "bye" in last or "thank" in last:
        return f"Take care, {preferred_name}. I'll call again tomorrow."
    return f"I'm listening, {preferred_name}. Tell me a little more about how you're doing this morning."


async def rosie_reply(
    *,
    preferred_name: str,
    continuity_notes: str,
    medications: list,
    transcript: list[dict],
) -> str:
    settings = get_settings()
    if not settings.openai_enabled:
        return _offline_rosie_reply(
            preferred_name=preferred_name,
            continuity_notes=continuity_notes,
            transcript=transcript,
        )

    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.openai_api_key)
        messages = build_rosie_messages(
            preferred_name=preferred_name,
            continuity_notes=continuity_notes,
            medications=medications,
            transcript=transcript,
        )
        resp = await client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,
            temperature=0.7,
            max_tokens=180,
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception:
        logger.exception("Rosie LLM call failed; using fallback")
        return _offline_rosie_reply(
            preferred_name=preferred_name,
            continuity_notes=continuity_notes,
            transcript=transcript,
        )


async def perceive_transcript(transcript: list[dict], senior_name: str) -> PerceptionSignals:
    settings = get_settings()
    if not settings.openai_enabled:
        return heuristic_perception(transcript)

    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.openai_api_key)
        messages = build_risk_analyst_messages(transcript, senior_name)
        resp = await client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,
            temperature=0.1,
            response_format={"type": "json_object"},
            max_tokens=500,
        )
        raw = resp.choices[0].message.content or "{}"
        data = json.loads(raw)
        return PerceptionSignals.model_validate(data)
    except Exception:
        logger.exception("Risk analyst LLM failed; using heuristics")
        return heuristic_perception(transcript)
