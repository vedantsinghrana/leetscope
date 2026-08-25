import datetime

import pytest

from app import review_service


def test_enqueue_wrong_problem_creates_item_due_immediately(db_session, user):
    review_service.enqueue_wrong_problem(db_session, user.id, "two-sum", "arrays")
    due = review_service.get_due_items(db_session, user.id)
    assert len(due) == 0  # box-0 interval is 1 day out, not due yet

    item = db_session.query(review_service.models.ReviewItem).one()
    assert item.problem_ref == "two-sum"
    assert item.box == 0
    assert item.mastered is False


def test_get_due_items_only_returns_items_whose_time_has_come(db_session, user):
    review_service.enqueue_wrong_problem(db_session, user.id, "two-sum", "arrays")
    item = db_session.query(review_service.models.ReviewItem).one()

    # backdate it into the past so it's due now
    item.next_review_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=1)
    db_session.commit()

    due = review_service.get_due_items(db_session, user.id)
    assert len(due) == 1
    assert due[0].problem_ref == "two-sum"


def test_enqueue_same_problem_twice_upserts_not_duplicates(db_session, user):
    review_service.enqueue_wrong_problem(db_session, user.id, "two-sum", "arrays")
    review_service.enqueue_wrong_problem(db_session, user.id, "two-sum", "arrays")
    count = db_session.query(review_service.models.ReviewItem).count()
    assert count == 1


def test_submit_review_correct_advances_box_and_pushes_out_next_review(db_session, user):
    review_service.enqueue_wrong_problem(db_session, user.id, "two-sum", "arrays")
    item = db_session.query(review_service.models.ReviewItem).one()

    updated = review_service.submit_review(db_session, item.id, correct=True)
    assert updated.box == 1
    assert updated.mastered is False
    assert updated.next_review_at > datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(days=2)


def test_submit_review_incorrect_resets_box(db_session, user):
    review_service.enqueue_wrong_problem(db_session, user.id, "two-sum", "arrays")
    item = db_session.query(review_service.models.ReviewItem).one()
    review_service.submit_review(db_session, item.id, correct=True)  # box -> 1

    updated = review_service.submit_review(db_session, item.id, correct=False)
    assert updated.box == 0
    assert updated.mastered is False


def test_submit_review_missing_item_raises(db_session):
    with pytest.raises(review_service.ReviewItemNotFound):
        review_service.submit_review(db_session, 999, correct=True)


def test_mastered_item_excluded_from_due_queue(db_session, user):
    review_service.enqueue_wrong_problem(db_session, user.id, "two-sum", "arrays")
    item = db_session.query(review_service.models.ReviewItem).one()

    # walk it through every box until mastered
    from app.testgen.spaced_repetition import BOX_INTERVALS_DAYS

    for _ in range(len(BOX_INTERVALS_DAYS)):
        item = review_service.submit_review(db_session, item.id, correct=True)

    assert item.mastered is True
    item.next_review_at = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(hours=1)
    db_session.commit()

    due = review_service.get_due_items(db_session, user.id)
    assert due == []
