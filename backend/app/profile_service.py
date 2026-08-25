"""Orchestrates ingestion -> persistence -> scoring. Routers call only this
module; it is the sole place that knows how to turn a fetch (live or manual)
into stored rows and a computed score.
"""

import json
from pathlib import Path

from sqlalchemy.orm import Session

from app import models
from app.ingestion.manual_import import parse_manual_csv
from app.ingestion.schema import NormalizedProfile
from app.ingestion.service import IngestionUnavailable, LeetCodeUserNotFound, fetch_profile
from app.scoring.engine import compute_score, topic_mastery_map
from app.scoring.topics import CORE_TOPICS

DATA_DIR = Path(__file__).parent / "data"

__all__ = [
    "fetch_and_process",
    "import_manual",
    "load_company_weights",
    "IngestionUnavailable",
    "LeetCodeUserNotFound",
    "NoSnapshotAvailable",
]


class NoSnapshotAvailable(Exception):
    """Live fetch failed and there is no prior snapshot to fall back to."""


def load_company_weights() -> dict[str, dict[str, float]]:
    with open(DATA_DIR / "companies_seed.json") as f:
        return json.load(f)


def _persist_snapshot(db: Session, user_id: int, profile: NormalizedProfile) -> models.ProfileSnapshot:
    snapshot = models.ProfileSnapshot(
        user_id=user_id,
        easy_solved=profile.easy_solved,
        medium_solved=profile.medium_solved,
        hard_solved=profile.hard_solved,
        acceptance_rate=profile.acceptance_rate,
        contest_rating=profile.contest_rating,
        active_days_90d=profile.active_days_90d,
        source=profile.source,
    )
    db.add(snapshot)
    db.flush()

    mastery = topic_mastery_map(profile)
    topic_solved = {stat.topic_name: stat.solved_count for stat in profile.topic_stats}
    for topic in CORE_TOPICS:
        db.add(
            models.TopicStat(
                snapshot_id=snapshot.id,
                topic_name=topic,
                solved_count=topic_solved.get(topic, 0),
                mastery_score=mastery[topic],
            )
        )

    db.commit()
    db.refresh(snapshot)
    return snapshot


def _compute_and_persist_score(
    db: Session,
    user_id: int,
    snapshot: models.ProfileSnapshot,
    profile: NormalizedProfile,
    target_company: str | None,
) -> models.Score:
    company_weights = None
    if target_company:
        company_weights = load_company_weights().get(target_company)

    breakdown = compute_score(profile, target_company_topic_weights=company_weights)

    score = models.Score(
        user_id=user_id,
        snapshot_id=snapshot.id,
        composite_score=breakdown.composite,
        volume_score=breakdown.volume,
        breadth_score=breakdown.breadth,
        contest_score=breakdown.contest,
        consistency_score=breakdown.consistency,
        quality_score=breakdown.quality,
        alignment_score=breakdown.alignment,
        target_company=target_company,
    )
    db.add(score)
    db.commit()
    db.refresh(score)
    return score


def _profile_from_last_snapshot(db: Session, user_id: int) -> NormalizedProfile | None:
    last = (
        db.query(models.ProfileSnapshot)
        .filter(models.ProfileSnapshot.user_id == user_id)
        .order_by(models.ProfileSnapshot.fetched_at.desc())
        .first()
    )
    if last is None:
        return None

    topic_rows = db.query(models.TopicStat).filter(models.TopicStat.snapshot_id == last.id).all()
    from app.ingestion.schema import NormalizedTopicStat

    return NormalizedProfile(
        username=last.user.leetcode_username or "",
        easy_solved=last.easy_solved,
        medium_solved=last.medium_solved,
        hard_solved=last.hard_solved,
        acceptance_rate=last.acceptance_rate,
        contest_rating=last.contest_rating,
        contest_global_ranking=None,
        contest_attended=0,
        active_days_90d=last.active_days_90d,
        topic_stats=[
            NormalizedTopicStat(topic_name=row.topic_name, solved_count=row.solved_count)
            for row in topic_rows
        ],
        source=last.source,
    )


def fetch_and_process(
    db: Session, user_id: int, username: str, target_company: str | None = None
) -> tuple[models.ProfileSnapshot, models.Score]:
    try:
        profile = fetch_profile(username)
    except IngestionUnavailable:
        profile = _profile_from_last_snapshot(db, user_id)
        if profile is None:
            raise NoSnapshotAvailable(
                "LeetCode fetch failed and no prior snapshot exists; use manual import"
            )

    snapshot = _persist_snapshot(db, user_id, profile)
    score = _compute_and_persist_score(db, user_id, snapshot, profile, target_company)
    return snapshot, score


def import_manual(
    db: Session, user_id: int, username: str, csv_text: str, target_company: str | None = None
) -> tuple[models.ProfileSnapshot, models.Score]:
    profile = parse_manual_csv(csv_text, username)
    snapshot = _persist_snapshot(db, user_id, profile)
    score = _compute_and_persist_score(db, user_id, snapshot, profile, target_company)
    return snapshot, score
