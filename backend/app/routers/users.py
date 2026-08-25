"""Minimal user provisioning. Full auth (NextAuth) lives on the frontend;
this endpoint is what the frontend calls right after sign-in to get-or-create
the corresponding `users` row so the rest of the API has a user_id to work
with. See README for the NextAuth integration point.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import models
from app.db import get_db

router = APIRouter(prefix="/api/users", tags=["users"])


class UpsertUserRequest(BaseModel):
    email: str
    display_name: str | None = None
    leetcode_username: str | None = None


class UserResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    email: str
    display_name: str | None
    leetcode_username: str | None


@router.post("", response_model=UserResponse)
def upsert_user(payload: UpsertUserRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == payload.email).first()
    if user is None:
        user = models.User(email=payload.email)
        db.add(user)

    if payload.display_name is not None:
        user.display_name = payload.display_name
    if payload.leetcode_username is not None:
        user.leetcode_username = payload.leetcode_username

    db.commit()
    db.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user
