from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import review_service, schemas
from app.db import get_db

router = APIRouter(prefix="/api/review", tags=["review"])


@router.get("/{user_id}/queue", response_model=list[schemas.ReviewItemResponse])
def get_review_queue(user_id: int, db: Session = Depends(get_db)):
    return review_service.get_due_items(db, user_id)


@router.post("/{item_id}/submit", response_model=schemas.ReviewItemResponse)
def submit_review(item_id: int, payload: schemas.ReviewSubmitRequest, db: Session = Depends(get_db)):
    try:
        return review_service.submit_review(db, item_id, payload.correct)
    except review_service.ReviewItemNotFound:
        raise HTTPException(status_code=404, detail=f"Review item {item_id} not found")
