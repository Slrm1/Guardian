"""Hard-rules risk engine.

Contract: LLM perceives → rules decide → humans act.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.schemas import PerceptionSignals, RiskFactor, RiskReport


@dataclass(frozen=True)
class Rule:
    id: str
    label: str
    weight: float
    action_floor: str  # minimum recommended_action if fired


RULES: list[Rule] = [
    Rule("FALL_REPORTED", "Fall or slip reported", 40, "urgent_call"),
    Rule("DIZZINESS", "Dizziness / unsteady", 15, "notify_caregiver"),
    Rule("PAIN_ACUTE", "Acute pain mentioned", 20, "notify_caregiver"),
    Rule("MEDS_MISSED", "Missed medication", 25, "notify_caregiver"),
    Rule("CONFUSION", "Confusion / disorientation", 35, "urgent_call"),
    Rule("DISTRESS", "Emotional distress", 15, "notify_caregiver"),
    Rule("LONELINESS", "Loneliness / isolation", 10, "notify_caregiver"),
    Rule("HELP_REQUESTED", "Asked for help / notify family", 20, "notify_caregiver"),
    Rule("REFUSED_HELP", "Minimizing / refused help after concern", 10, "notify_caregiver"),
]

ACTION_RANK = {
    "none": 0,
    "log_only": 1,
    "notify_caregiver": 2,
    "urgent_call": 3,
    "emergency": 4,
}

LEVEL_THRESHOLDS = (
    (70, "critical"),
    (45, "high"),
    (20, "moderate"),
    (0, "low"),
)


def _text_blob(transcript: list[dict]) -> str:
    return " ".join(t.get("text", "") for t in transcript).lower()


def heuristic_perception(transcript: list[dict]) -> PerceptionSignals:
    """Offline perception when OpenAI is unavailable — still feeds hard rules."""
    blob = _text_blob(transcript)
    senior_lines = [t.get("text", "") for t in transcript if t.get("role") == "senior"]

    fall = bool(re.search(r"\b(slip(?:ped)?|fell|fall|fallen)\b", blob))
    pain = bool(re.search(r"\b(hurt|pain|sore|aching|hip)\b", blob))
    meds = bool(re.search(r"\b(forgot .+pill|missed .+pill|forgot .+med|missed .+med|evening pills)\b", blob))
    lonely = bool(re.search(r"\b(lonely|quiet|miss people|nobody.?s called|days stretch)\b", blob))
    confused = bool(re.search(r"\b(who is this|what day|can.?t find|looks wrong|disoriented|foggy)\b", blob))
    distress = bool(re.search(r"\b(dizzy|worried|need help|please tell)\b", blob))
    help_req = bool(re.search(r"\b(please tell|need help|let (them|family) know)\b", blob))
    refused = bool(re.search(r"\bdidn.?t want to worry\b", blob))

    mood = "neutral"
    if confused:
        mood = "confused"
    elif fall or distress:
        mood = "distressed"
    elif lonely:
        mood = "low"
    elif re.search(r"\b(pretty good|wonderful|feeling good|fine)\b", blob):
        mood = "positive"

    continuity = ""
    for line in senior_lines:
        if "crossword" in line.lower():
            continuity = "Finished 14-across on the crossword"
            break
        if "porch" in line.lower():
            continuity = "Planning to sit on the porch"
            break
        if "violet" in line.lower():
            continuity = "Keeping the violets watered"
            break
        if "shortbread" in line.lower():
            continuity = "Still thinking about lemon shortbread"
            break
    if not continuity and senior_lines:
        continuity = senior_lines[0][:120]

    summary_bits = []
    if fall:
        summary_bits.append("Reported a fall/slip with ongoing discomfort.")
    if meds:
        summary_bits.append("Acknowledged missed medications.")
    if lonely:
        summary_bits.append("Expressed loneliness / quiet house.")
    if confused:
        summary_bits.append("Showed confusion about time/place.")
    if not summary_bits:
        summary_bits.append("Routine check-in with no major red flags.")

    return PerceptionSignals(
        mood=mood,
        pain_mentioned=pain,
        fall_mentioned=fall,
        medication_missed=meds,
        loneliness=lonely,
        confusion=confused,
        distress=distress or help_req,
        refused_help=refused,
        topics=[t for t, on in [
            ("fall", fall), ("pain", pain), ("medications", meds),
            ("loneliness", lonely), ("confusion", confused),
        ] if on],
        notable_quotes=senior_lines[-2:] if senior_lines else [],
        continuity_to_remember=continuity,
        summary=" ".join(summary_bits),
    )


def evaluate_rules(perception: PerceptionSignals, transcript: list[dict]) -> tuple[list[RiskFactor], list[str], str]:
    blob = _text_blob(transcript)
    fired: list[RiskFactor] = []
    rule_ids: list[str] = []
    action = "none"

    def fire(rule: Rule, evidence: str) -> None:
        nonlocal action
        fired.append(RiskFactor(code=rule.id, label=rule.label, weight=rule.weight, evidence=evidence))
        rule_ids.append(rule.id)
        if ACTION_RANK[rule.action_floor] > ACTION_RANK[action]:
            action = rule.action_floor

    lookup = {r.id: r for r in RULES}

    if perception.fall_mentioned:
        fire(lookup["FALL_REPORTED"], "Senior described a fall or slip")
    if re.search(r"\bdizzy\b", blob):
        fire(lookup["DIZZINESS"], "Dizziness mentioned in transcript")
    if perception.pain_mentioned:
        fire(lookup["PAIN_ACUTE"], "Pain or soreness mentioned")
    if perception.medication_missed:
        fire(lookup["MEDS_MISSED"], "Missed medication acknowledged")
    if perception.confusion:
        fire(lookup["CONFUSION"], "Confusion / disorientation signals")
    if perception.distress:
        fire(lookup["DISTRESS"], "Distress or help-seeking language")
    if perception.loneliness:
        fire(lookup["LONELINESS"], "Loneliness / isolation")
    if re.search(r"\b(need help|please tell|let .+ know)\b", blob):
        fire(lookup["HELP_REQUESTED"], "Senior asked that family be notified")
    if perception.refused_help:
        fire(lookup["REFUSED_HELP"], "Tried to avoid worrying others after a concern")

    # Critical escalation: fall + (dizzy|can't walk|need help)
    if perception.fall_mentioned and (
        re.search(r"\b(dizzy|need help|walking is sore|can.?t)\b", blob)
    ):
        action = "urgent_call" if ACTION_RANK[action] < ACTION_RANK["urgent_call"] else action
        if ACTION_RANK[action] < ACTION_RANK["emergency"] and re.search(r"\bneed help\b", blob):
            # Still urgent_call for demo safety — humans act, we don't auto-dial 911
            action = "urgent_call"

    if not fired:
        action = "log_only"

    return fired, rule_ids, action


def score_to_level(score: float) -> str:
    for threshold, level in LEVEL_THRESHOLDS:
        if score >= threshold:
            return level
    return "low"


def build_caregiver_message(senior_name: str, level: str, perception: PerceptionSignals, factors: list[RiskFactor]) -> str:
    tops = ", ".join(f.label for f in factors[:3]) or "routine check-in"
    return (
        f"Guardian alert ({level.upper()}) for {senior_name}: {perception.summary} "
        f"Signals: {tops}. Please check in soon."
    )


def build_risk_report(
    *,
    checkin_id: int,
    senior_id: int,
    senior_name: str,
    perception: PerceptionSignals,
    transcript: list[dict],
) -> RiskReport:
    factors, rules_fired, action = evaluate_rules(perception, transcript)
    score = min(100.0, sum(f.weight for f in factors))
    level = score_to_level(score)

    # Align action with level floors
    if level == "critical" and ACTION_RANK[action] < ACTION_RANK["urgent_call"]:
        action = "urgent_call"
    elif level == "high" and ACTION_RANK[action] < ACTION_RANK["notify_caregiver"]:
        action = "notify_caregiver"
    elif level == "low" and action == "none":
        action = "log_only"

    human_must_act = action in {"notify_caregiver", "urgent_call", "emergency"}

    return RiskReport(
        checkin_id=checkin_id,
        senior_id=senior_id,
        risk_level=level,  # type: ignore[arg-type]
        risk_score=score,
        perception=perception,
        factors=factors,
        rules_fired=rules_fired,
        recommended_action=action,  # type: ignore[arg-type]
        caregiver_message=build_caregiver_message(senior_name, level, perception, factors),
        human_must_act=human_must_act,
    )
