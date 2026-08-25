import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db import Base, SessionLocal, engine
from app.routers import companies, profile, recommendations, review, tests, users
from app.seed import seed_companies

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="LeetScope API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router)
app.include_router(profile.router)
app.include_router(companies.router)
app.include_router(recommendations.router)
app.include_router(tests.router)
app.include_router(review.router)


@app.on_event("startup")
def on_startup():
    # Dev convenience: for sqlite, create tables directly. Postgres deployments
    # should run `alembic upgrade head` instead (see backend/README).
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_companies(db)
    finally:
        db.close()


@app.get("/health")
def health():
    return {"status": "ok"}
