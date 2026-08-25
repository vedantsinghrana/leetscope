import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db import Base


def utcnow():
    # Naive UTC by convention, not tz-aware: a plain DateTime column drops
    # tzinfo on round-trip under both SQLite and Postgres, so mixing
    # tz-aware writes with tz-aware comparisons after a read-back raises
    # TypeError. Every datetime in this app is UTC; naive keeps read and
    # write values comparable.
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    display_name = Column(String, nullable=True)
    leetcode_username = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    snapshots = relationship("ProfileSnapshot", back_populates="user")
    scores = relationship("Score", back_populates="user")
    tests = relationship("Test", back_populates="user")


class ProfileSnapshot(Base):
    __tablename__ = "profile_snapshots"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    fetched_at = Column(DateTime, default=utcnow)
    easy_solved = Column(Integer, default=0)
    medium_solved = Column(Integer, default=0)
    hard_solved = Column(Integer, default=0)
    acceptance_rate = Column(Float, nullable=True)
    contest_rating = Column(Float, nullable=True)
    active_days_90d = Column(Integer, default=0)
    source = Column(String, default="live")  # "live" | "manual"

    user = relationship("User", back_populates="snapshots")
    topic_stats = relationship("TopicStat", back_populates="snapshot")
    scores = relationship("Score", back_populates="snapshot")


class TopicStat(Base):
    __tablename__ = "topic_stats"

    id = Column(Integer, primary_key=True)
    snapshot_id = Column(Integer, ForeignKey("profile_snapshots.id"), nullable=False)
    topic_name = Column(String, nullable=False)
    solved_count = Column(Integer, default=0)
    mastery_score = Column(Float, default=0.0)

    snapshot = relationship("ProfileSnapshot", back_populates="topic_stats")


class Score(Base):
    __tablename__ = "scores"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    snapshot_id = Column(Integer, ForeignKey("profile_snapshots.id"), nullable=False)
    composite_score = Column(Float, nullable=False)
    volume_score = Column(Float, nullable=False)
    breadth_score = Column(Float, nullable=False)
    contest_score = Column(Float, nullable=True)
    consistency_score = Column(Float, nullable=False)
    quality_score = Column(Float, nullable=True)
    alignment_score = Column(Float, nullable=True)
    target_company = Column(String, nullable=True)
    computed_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="scores")
    snapshot = relationship("ProfileSnapshot", back_populates="scores")


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)

    topic_weights = relationship("CompanyTopicWeight", back_populates="company")


class CompanyTopicWeight(Base):
    __tablename__ = "company_topic_weights"

    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    topic_name = Column(String, nullable=False)
    frequency_weight = Column(Float, nullable=False)
    last_updated = Column(DateTime, default=utcnow)

    company = relationship("Company", back_populates="topic_weights")


class Test(Base):
    __tablename__ = "tests"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    target_company = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    status = Column(String, default="in_progress")  # in_progress | completed
    num_questions = Column(Integer, default=8)

    user = relationship("User", back_populates="tests")
    questions = relationship("TestQuestion", back_populates="test")
    result = relationship("TestResult", back_populates="test", uselist=False)


class TestQuestion(Base):
    __tablename__ = "test_questions"

    id = Column(Integer, primary_key=True)
    test_id = Column(Integer, ForeignKey("tests.id"), nullable=False)
    topic_name = Column(String, nullable=False)
    difficulty = Column(String, nullable=False)  # easy | medium | hard
    order_index = Column(Integer, nullable=False)
    problem_ref = Column(String, nullable=False)
    correct = Column(Boolean, nullable=True)
    time_taken_sec = Column(Integer, nullable=True)

    test = relationship("Test", back_populates="questions")


class TestResult(Base):
    __tablename__ = "test_results"

    id = Column(Integer, primary_key=True)
    test_id = Column(Integer, ForeignKey("tests.id"), nullable=False)
    score = Column(Float, nullable=False)
    time_taken_sec = Column(Integer, nullable=False)
    weak_topics_after = Column(JSON, nullable=True)

    test = relationship("Test", back_populates="result")


class ReviewItem(Base):
    """A problem the user answered incorrectly, on a Leitner-style spaced
    repetition schedule (app/testgen/spaced_repetition.py) until mastered."""

    __tablename__ = "review_items"
    __table_args__ = (UniqueConstraint("user_id", "problem_ref", name="uq_review_item_user_problem"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    problem_ref = Column(String, nullable=False)
    topic_name = Column(String, nullable=False)
    box = Column(Integer, default=0)
    mastered = Column(Boolean, default=False)
    next_review_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=utcnow)
    last_reviewed_at = Column(DateTime, nullable=True)

    user = relationship("User")
