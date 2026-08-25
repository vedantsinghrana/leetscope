import datetime

from pydantic import BaseModel


class ProfileFetchRequest(BaseModel):
    user_id: int
    username: str


class ManualImportRequest(BaseModel):
    user_id: int
    username: str
    csv_text: str


class ProfileSnapshotResponse(BaseModel):
    id: int
    username: str
    easy_solved: int
    medium_solved: int
    hard_solved: int
    acceptance_rate: float | None
    contest_rating: float | None
    active_days_90d: int
    source: str
    fetched_at: datetime.datetime


class ScoreBreakdownResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    composite_score: float
    volume_score: float
    breadth_score: float
    contest_score: float | None
    consistency_score: float
    quality_score: float | None
    alignment_score: float | None
    target_company: str | None
    computed_at: datetime.datetime


class ResumeBulletsResponse(BaseModel):
    bullets: list[str]


class TopicStatResponse(BaseModel):
    topic_name: str
    solved_count: int
    mastery_score: float
    bucket: str


class CompanyResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str


class RecommendationRequest(BaseModel):
    user_id: int
    target_company: str


class GapItemResponse(BaseModel):
    topic: str
    mastery: float
    bucket: str
    company_weight: float
    gap_score: float


class TestGenerateRequest(BaseModel):
    user_id: int
    target_company: str | None = None
    num_questions: int = 8


class TestQuestionResponse(BaseModel):
    id: int
    topic_name: str
    difficulty: str
    order_index: int
    problem_ref: str


class TestGenerateResponse(BaseModel):
    test_id: int
    target_company: str | None
    num_questions: int
    question_index: int
    current_question: TestQuestionResponse


class TestAnswerRequest(BaseModel):
    question_id: int
    correct: bool
    time_taken_sec: int


class TestResultResponse(BaseModel):
    test_id: int
    score: float
    time_taken_sec: int
    weak_topics_after: list[str]


class TestSubmitResponse(BaseModel):
    status: str  # "in_progress" | "completed"
    question_index: int
    num_questions: int
    next_question: TestQuestionResponse | None = None
    result: TestResultResponse | None = None


class ReviewItemResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    problem_ref: str
    topic_name: str
    box: int
    mastered: bool
    next_review_at: datetime.datetime


class ReviewSubmitRequest(BaseModel):
    correct: bool
