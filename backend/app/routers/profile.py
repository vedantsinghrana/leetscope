from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.db import get_db
from app.ingestion.manual_import import ManualImportError
from app.profile_service import (
    LeetCodeUserNotFound,
    NoSnapshotAvailable,
    fetch_and_process,
    import_manual,
)
from app.rate_limit import check_and_set_cooldown
from app.scoring.resume import generate_resume_bullets
from app.scoring.topics import mastery_bucket

router = APIRouter(prefix="/api/profile", tags=["profile"])


def _snapshot_response(snapshot: models.ProfileSnapshot, username: str) -> schemas.ProfileSnapshotResponse:
    return schemas.ProfileSnapshotResponse(
        id=snapshot.id,
        username=username,
        easy_solved=snapshot.easy_solved,
        medium_solved=snapshot.medium_solved,
        hard_solved=snapshot.hard_solved,
        acceptance_rate=snapshot.acceptance_rate,
        contest_rating=snapshot.contest_rating,
        active_days_90d=snapshot.active_days_90d,
        source=snapshot.source,
        fetched_at=snapshot.fetched_at,
    )


@router.post("/fetch", response_model=schemas.ProfileSnapshotResponse)
def fetch_profile_endpoint(
    payload: schemas.ProfileFetchRequest,
    target_company: str | None = None,
    db: Session = Depends(get_db),
):
    if not check_and_set_cooldown(payload.user_id):
        raise HTTPException(status_code=429, detail="Please wait before refreshing again")

    try:
        snapshot, _score = fetch_and_process(db, payload.user_id, payload.username, target_company)
    except LeetCodeUserNotFound:
        raise HTTPException(status_code=404, detail=f"LeetCode user '{payload.username}' not found")
    except NoSnapshotAvailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    return _snapshot_response(snapshot, payload.username)


@router.post("/manual-import", response_model=schemas.ProfileSnapshotResponse)
def manual_import_endpoint(payload: schemas.ManualImportRequest, db: Session = Depends(get_db)):
    try:
        snapshot, _score = import_manual(db, payload.user_id, payload.username, payload.csv_text)
    except ManualImportError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return _snapshot_response(snapshot, payload.username)


@router.get("/{user_id}/score", response_model=schemas.ScoreBreakdownResponse)
def get_latest_score(user_id: int, db: Session = Depends(get_db)):
    score = (
        db.query(models.Score)
        .filter(models.Score.user_id == user_id)
        .order_by(models.Score.computed_at.desc())
        .first()
    )
    if score is None:
        raise HTTPException(status_code=404, detail="No score computed yet for this user")
    return score


@router.get("/{user_id}/history", response_model=list[schemas.ScoreBreakdownResponse])
def get_score_history(user_id: int, db: Session = Depends(get_db)):
    return (
        db.query(models.Score)
        .filter(models.Score.user_id == user_id)
        .order_by(models.Score.computed_at.asc())
        .all()
    )


@router.get("/{user_id}/topics", response_model=list[schemas.TopicStatResponse])
def get_topics(user_id: int, db: Session = Depends(get_db)):
    last_snapshot = (
        db.query(models.ProfileSnapshot)
        .filter(models.ProfileSnapshot.user_id == user_id)
        .order_by(models.ProfileSnapshot.fetched_at.desc())
        .first()
    )
    if last_snapshot is None:
        raise HTTPException(status_code=404, detail="No profile snapshot yet for this user")

    rows = db.query(models.TopicStat).filter(models.TopicStat.snapshot_id == last_snapshot.id).all()
    return [
        schemas.TopicStatResponse(
            topic_name=row.topic_name,
            solved_count=row.solved_count,
            mastery_score=row.mastery_score,
            bucket=mastery_bucket(row.mastery_score),
        )
        for row in rows
    ]


@router.get("/{user_id}/resume-bullets", response_model=schemas.ResumeBulletsResponse)
def get_resume_bullets(user_id: int, db: Session = Depends(get_db)):
    last_snapshot = (
        db.query(models.ProfileSnapshot)
        .filter(models.ProfileSnapshot.user_id == user_id)
        .order_by(models.ProfileSnapshot.fetched_at.desc())
        .first()
    )
    if last_snapshot is None:
        raise HTTPException(status_code=404, detail="No profile snapshot yet for this user")

    latest_score = (
        db.query(models.Score)
        .filter(models.Score.user_id == user_id)
        .order_by(models.Score.computed_at.desc())
        .first()
    )
    topic_rows = db.query(models.TopicStat).filter(models.TopicStat.snapshot_id == last_snapshot.id).all()
    topic_mastery = {row.topic_name: row.mastery_score for row in topic_rows}

    bullets = generate_resume_bullets(
        easy_solved=last_snapshot.easy_solved,
        medium_solved=last_snapshot.medium_solved,
        hard_solved=last_snapshot.hard_solved,
        acceptance_rate=last_snapshot.acceptance_rate,
        contest_rating=last_snapshot.contest_rating,
        composite_score=latest_score.composite_score if latest_score else 0.0,
        topic_mastery=topic_mastery,
    )
    return schemas.ResumeBulletsResponse(bullets=bullets)
