"""Orchestrates the mock-test lifecycle: generation, per-answer adaptive
difficulty adjustment, and feeding results back into topic_stats.

Adaptive difficulty only means something as a per-question interaction, so
/api/tests/:testId/submit here takes ONE answer at a time and returns either
the next (freshly chosen) question or the final result -- not a batch of
answers for an already-fixed question list.
"""

import json
import random
from pathlib import Path

from sqlalchemy.orm import Session

from app import models, review_service
from app.profile_service import load_company_weights
from app.scoring.topics import CORE_TOPICS
from app.testgen.adaptive import AdaptiveState, DIFFICULTY_LEVELS, next_difficulty
from app.testgen.generator import select_topics

DATA_DIR = Path(__file__).parent / "data"


class TestNotFound(Exception):
    __test__ = False  # not a pytest test class despite the name


class QuestionNotFound(Exception):
    pass


def load_problem_pool() -> list[dict]:
    with open(DATA_DIR / "problems_seed.json") as f:
        return json.load(f)


def _topic_mastery_for_user(db: Session, user_id: int) -> dict[str, float]:
    last_snapshot = (
        db.query(models.ProfileSnapshot)
        .filter(models.ProfileSnapshot.user_id == user_id)
        .order_by(models.ProfileSnapshot.fetched_at.desc())
        .first()
    )
    if last_snapshot is None:
        return {}
    rows = db.query(models.TopicStat).filter(models.TopicStat.snapshot_id == last_snapshot.id).all()
    return {row.topic_name: row.mastery_score for row in rows}


def _selected_topics(db: Session, user_id: int, target_company: str | None) -> list[str]:
    topic_mastery = _topic_mastery_for_user(db, user_id)
    company_weights = load_company_weights().get(target_company) if target_company else None
    return select_topics(topic_mastery, company_weights) or list(CORE_TOPICS)


def _initial_difficulty_index(composite_score: float | None) -> int:
    if composite_score is not None and composite_score >= 70:
        return 1  # medium
    return 0  # easy


def _pick_problem(pool: list[dict], topic: str, difficulty: str, used_refs: set[str]) -> dict | None:
    for candidates in (
        [p for p in pool if p["topic_name"] == topic and p["difficulty"] == difficulty and p["problem_ref"] not in used_refs],
        [p for p in pool if p["difficulty"] == difficulty and p["problem_ref"] not in used_refs],
        [p for p in pool if p["problem_ref"] not in used_refs],
    ):
        if candidates:
            return random.choice(candidates)
    return None


def start_test(
    db: Session, user_id: int, target_company: str | None, num_questions: int = 8
) -> tuple[models.Test, models.TestQuestion]:
    topics = _selected_topics(db, user_id, target_company)

    latest_score = (
        db.query(models.Score)
        .filter(models.Score.user_id == user_id)
        .order_by(models.Score.computed_at.desc())
        .first()
    )
    start_index = _initial_difficulty_index(latest_score.composite_score if latest_score else None)
    difficulty = DIFFICULTY_LEVELS[start_index]

    test = models.Test(user_id=user_id, target_company=target_company, num_questions=num_questions)
    db.add(test)
    db.flush()

    pool = load_problem_pool()
    chosen = _pick_problem(pool, topics[0], difficulty, used_refs=set())
    question = models.TestQuestion(
        test_id=test.id,
        topic_name=chosen["topic_name"] if chosen else topics[0],
        difficulty=difficulty,
        order_index=0,
        problem_ref=chosen["problem_ref"] if chosen else f"{topics[0]}-practice",
    )
    db.add(question)
    db.commit()
    db.refresh(test)
    db.refresh(question)
    return test, question


def _update_topic_mastery_from_test(db: Session, user_id: int, answered_questions: list[models.TestQuestion]) -> None:
    last_snapshot = (
        db.query(models.ProfileSnapshot)
        .filter(models.ProfileSnapshot.user_id == user_id)
        .order_by(models.ProfileSnapshot.fetched_at.desc())
        .first()
    )
    if last_snapshot is None:
        return

    by_topic: dict[str, list[bool]] = {}
    for q in answered_questions:
        by_topic.setdefault(q.topic_name, []).append(bool(q.correct))

    step = 0.05
    for topic, results in by_topic.items():
        row = (
            db.query(models.TopicStat)
            .filter(models.TopicStat.snapshot_id == last_snapshot.id, models.TopicStat.topic_name == topic)
            .first()
        )
        if row is None:
            continue
        accuracy = sum(results) / len(results)
        if accuracy >= 0.5:
            row.mastery_score = min(row.mastery_score + step, 1.0)
        else:
            row.mastery_score = max(row.mastery_score - step, 0.0)
    db.commit()


def submit_answer(
    db: Session, test_id: int, question_id: int, correct: bool, time_taken_sec: int
) -> tuple[str, models.TestQuestion | None, models.TestResult | None, int]:
    """Returns (status, next_question_or_None, result_or_None, question_index)."""
    test = db.query(models.Test).filter(models.Test.id == test_id).first()
    if test is None:
        raise TestNotFound(test_id)

    question = (
        db.query(models.TestQuestion)
        .filter(models.TestQuestion.id == question_id, models.TestQuestion.test_id == test_id)
        .first()
    )
    if question is None:
        raise QuestionNotFound(question_id)

    question.correct = correct
    question.time_taken_sec = time_taken_sec
    db.commit()

    if not correct:
        review_service.enqueue_wrong_problem(db, test.user_id, question.problem_ref, question.topic_name)

    answered = (
        db.query(models.TestQuestion)
        .filter(models.TestQuestion.test_id == test_id)
        .order_by(models.TestQuestion.order_index)
        .all()
    )
    next_index = len(answered)

    if next_index >= test.num_questions:
        correct_count = sum(1 for q in answered if q.correct)
        total_time = sum(q.time_taken_sec or 0 for q in answered)
        score_pct = (correct_count / len(answered)) * 100 if answered else 0.0
        wrong_topics = sorted({q.topic_name for q in answered if not q.correct})

        _update_topic_mastery_from_test(db, test.user_id, answered)

        test.status = "completed"
        result = models.TestResult(
            test_id=test.id, score=score_pct, time_taken_sec=total_time, weak_topics_after=wrong_topics
        )
        db.add(result)
        db.commit()
        db.refresh(result)
        return "completed", None, result, next_index

    current_state = AdaptiveState(difficulty_index=DIFFICULTY_LEVELS.index(question.difficulty))
    new_state = next_difficulty(current_state, correct, time_taken_sec)

    topics = _selected_topics(db, test.user_id, test.target_company)
    next_topic = topics[next_index % len(topics)]

    pool = load_problem_pool()
    used_refs = {q.problem_ref for q in answered}
    chosen = _pick_problem(pool, next_topic, new_state.difficulty, used_refs)

    next_question = models.TestQuestion(
        test_id=test.id,
        topic_name=chosen["topic_name"] if chosen else next_topic,
        difficulty=new_state.difficulty,
        order_index=next_index,
        problem_ref=chosen["problem_ref"] if chosen else f"{next_topic}-practice-{next_index}",
    )
    db.add(next_question)
    db.commit()
    db.refresh(next_question)
    return "in_progress", next_question, None, next_index
