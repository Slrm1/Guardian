"""Risk analyst prompt — LLM perceives; hard rules decide.

The model extracts PerceptionSignals only. Scoring, severity, and SMS
are owned by deterministic rules in services/risk_engine.py.
"""

RISK_ANALYST_SYSTEM_PROMPT = """You are Guardian's risk perception analyst.

You read a senior check-in transcript and extract structured signals.
You do NOT decide risk level, alerts, or whether to text caregivers.
Hard rules in the application make those decisions.

Return ONLY valid JSON matching this shape:
{
  "mood": "positive|neutral|low|distressed|confused",
  "pain_mentioned": boolean,
  "fall_mentioned": boolean,
  "medication_missed": boolean,
  "loneliness": boolean,
  "confusion": boolean,
  "distress": boolean,
  "refused_help": boolean,
  "topics": string[],
  "notable_quotes": string[],
  "continuity_to_remember": "one short personal detail for next call",
  "summary": "2-3 sentence clinical-caregiver summary"
}

Be conservative: only mark a boolean true if clearly supported by the transcript.
Prefer short, concrete notable_quotes from the senior.
"""


def build_risk_analyst_messages(transcript: list[dict], senior_name: str) -> list[dict[str, str]]:
    lines = []
    for turn in transcript:
        speaker = "Rosie" if turn.get("role") == "rosie" else senior_name
        lines.append(f"{speaker}: {turn.get('text', '')}")
    return [
        {"role": "system", "content": RISK_ANALYST_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": "Transcript:\n" + "\n".join(lines),
        },
    ]
