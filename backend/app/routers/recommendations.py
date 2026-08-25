from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.db import get_db
from app.profile_service import load_company_weights
from app.recommendation.gap_analysis import analyze_gap

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


@router.post("", response_model=list[schemas.GapItemResponse])
def get_recommendations(payload: schemas.RecommendationRequest, db: Session = Depends(get_db)):
    company_weights = load_company_weights().get(payload.target_company)
    if company_weights is None:
        raise HTTPException(status_code=404, detail=f"Unknown company '{payload.target_company}'")

    last_snapshot = (
        db.query(models.ProfileSnapshot)
        .filter(models.ProfileSnapshot.user_id == payload.user_id)
        .order_by(models.ProfileSnapshot.fetched_at.desc())
        .first()
    )
    if last_snapshot is None:
        raise HTTPException(status_code=404, detail="No profile snapshot yet for this user")

    topic_rows = db.query(models.TopicStat).filter(models.TopicStat.snapshot_id == last_snapshot.id).all()
    topic_mastery = {row.topic_name: row.mastery_score for row in topic_rows}

    gap_items = analyze_gap(topic_mastery, company_weights)
    return [
        schemas.GapItemResponse(
            topic=item.topic,
            mastery=item.mastery,
            bucket=item.bucket,
            company_weight=item.company_weight,
            gap_score=item.gap_score,
        )
        for item in gap_items
    ]
