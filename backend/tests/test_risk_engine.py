"""Unit tests for hard-rule risk engine — no LLM required."""

from app.services.risk_engine import build_risk_report, heuristic_perception


def test_fall_scenario_escalates():
    transcript = [
        {"role": "rosie", "text": "How are you feeling?"},
        {
            "role": "senior",
            "text": "I slipped in the bathroom last night. My hip hurts and I'm a little dizzy.",
        },
        {"role": "rosie", "text": "Should I let your family know?"},
        {"role": "senior", "text": "Okay. Please tell them. I think I need help."},
    ]
    perception = heuristic_perception(transcript)
    assert perception.fall_mentioned is True
    report = build_risk_report(
        checkin_id=1,
        senior_id=1,
        senior_name="Dorothy",
        perception=perception,
        transcript=transcript,
    )
    assert report.risk_level in {"high", "critical"}
    assert report.human_must_act is True
    assert report.recommended_action in {"notify_caregiver", "urgent_call", "emergency"}
    assert "FALL_REPORTED" in report.rules_fired


def test_healthy_stays_low():
    transcript = [
        {"role": "rosie", "text": "How are you?"},
        {"role": "senior", "text": "Feeling pretty good. Slept fine and took my pills."},
        {"role": "rosie", "text": "Bye for now."},
    ]
    perception = heuristic_perception(transcript)
    report = build_risk_report(
        checkin_id=2,
        senior_id=1,
        senior_name="Dorothy",
        perception=perception,
        transcript=transcript,
    )
    assert report.risk_level == "low"
    assert report.human_must_act is False
    assert report.recommended_action == "log_only"
