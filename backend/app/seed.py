from sqlalchemy.orm import Session

from app.models import Caregiver, Senior


def seed_if_empty(db: Session) -> None:
    if db.query(Senior).count() > 0:
        return

    dorothy = Senior(
        name="Dorothy Whitfield",
        preferred_name="Dorothy",
        phone="+15550100001",
        timezone="America/New_York",
        check_in_hour=9,
        continuity_notes="Yesterday she was stuck on 14-across in the Tuesday crossword.",
        medications=["Lisinopril 10mg", "Vitamin D"],
        conditions=["hypertension", "mild arthritis"],
    )
    db.add(dorothy)
    db.flush()

    db.add(
        Caregiver(
            senior_id=dorothy.id,
            name="Maya Whitfield",
            phone="+15550100999",
            email="maya@example.com",
            relationship_label="daughter",
            is_primary=True,
            notify_sms=True,
        )
    )

    harold = Senior(
        name="Harold Chen",
        preferred_name="Harold",
        phone="+15550100002",
        timezone="America/Los_Angeles",
        check_in_hour=10,
        continuity_notes="He was looking forward to walking the dog around the park loop.",
        medications=["Metformin", "Atorvastatin"],
        conditions=["type 2 diabetes"],
    )
    db.add(harold)
    db.flush()
    db.add(
        Caregiver(
            senior_id=harold.id,
            name="Lisa Chen",
            phone="+15550100888",
            email="lisa@example.com",
            relationship_label="daughter",
            is_primary=True,
            notify_sms=True,
        )
    )
    db.commit()
