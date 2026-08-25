"""Persistence layer for the spaced-repetition queue. The scheduling math
itself lives in app/testgen/spaced_repetition.py (pure, unit-tested); this
module just applies it against the DB.
"""

import datetime

from sqlalchemy.orm import Session

from app import models
from app.testgen.spaced_repetition import BOX_INTERVALS_DAYS, next_box_state


class ReviewItemNotFound(Exception):
    pass


def _utcnow() -> datetime.datetime:
    # Naive UTC, matching app.models.utcnow() -- see the comment there for why.
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def enqueue_wrong_problem(db: Session, user_id: int, problem_ref: str, topic_name: str) -> None:
    """Called whenever a test question is answered incorrectly. Upserts the
    problem into the user's review queue, always resetting it to box 0 --
    getting it wrong again means it needs the short review interval again,
    even if it had previously advanced.
    """
    existing = (
        db.query(models.ReviewItem)
        .filter(models.ReviewItem.user_id == user_id, models.ReviewItem.problem_ref == problem_ref)
        .first()
    )
    now = _utcnow()
    next_review_at = now + datetime.timedelta(days=BOX_INTERVALS_DAYS[0])

    if existing:
        existing.box = 0
        existing.mastered = False
        existing.topic_name = topic_name
        existing.next_review_at = next_review_at
        existing.last_reviewed_at = now
    else:
        db.add(
            models.ReviewItem(
                user_id=user_id,
                problem_ref=problem_ref,
                topic_name=topic_name,
                box=0,
                next_review_at=next_review_at,
            )
        )
    db.commit()


def get_due_items(db: Session, user_id: int) -> list[models.ReviewItem]:
    now = _utcnow()
    return (
        db.query(models.ReviewItem)
        .filter(
            models.ReviewItem.user_id == user_id,
            models.ReviewItem.mastered.is_(False),
            models.ReviewItem.next_review_at <= now,
        )
        .order_by(models.ReviewItem.next_review_at)
        .all()
    )


def submit_review(db: Session, item_id: int, correct: bool) -> models.ReviewItem:
    item = db.query(models.ReviewItem).filter(models.ReviewItem.id == item_id).first()
    if item is None:
        raise ReviewItemNotFound(item_id)

    new_box, interval_days, mastered = next_box_state(item.box, correct)
    now = _utcnow()

    item.box = new_box
    item.mastered = mastered
    item.last_reviewed_at = now
    item.next_review_at = now + datetime.timedelta(days=interval_days)

    db.commit()
    db.refresh(item)
    return item
