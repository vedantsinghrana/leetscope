from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas, test_service
from app.db import get_db

router = APIRouter(prefix="/api/tests", tags=["tests"])


def _question_response(question: models.TestQuestion) -> schemas.TestQuestionResponse:
    return schemas.TestQuestionResponse(
        id=question.id,
        topic_name=question.topic_name,
        difficulty=question.difficulty,
        order_index=question.order_index,
        problem_ref=question.problem_ref,
    )


@router.post("/generate", response_model=schemas.TestGenerateResponse)
def generate_test(payload: schemas.TestGenerateRequest, db: Session = Depends(get_db)):
    test, question = test_service.start_test(
        db, payload.user_id, payload.target_company, payload.num_questions
    )
    return schemas.TestGenerateResponse(
        test_id=test.id,
        target_company=test.target_company,
        num_questions=test.num_questions,
        question_index=0,
        current_question=_question_response(question),
    )


@router.post("/{test_id}/submit", response_model=schemas.TestSubmitResponse)
def submit_answer(test_id: int, payload: schemas.TestAnswerRequest, db: Session = Depends(get_db)):
    try:
        status, next_question, result, question_index = test_service.submit_answer(
            db, test_id, payload.question_id, payload.correct, payload.time_taken_sec
        )
    except test_service.TestNotFound:
        raise HTTPException(status_code=404, detail=f"Test {test_id} not found")
    except test_service.QuestionNotFound:
        raise HTTPException(status_code=404, detail=f"Question {payload.question_id} not found on this test")

    test = db.query(models.Test).filter(models.Test.id == test_id).first()

    return schemas.TestSubmitResponse(
        status=status,
        question_index=question_index,
        num_questions=test.num_questions,
        next_question=_question_response(next_question) if next_question else None,
        result=(
            schemas.TestResultResponse(
                test_id=test_id,
                score=result.score,
                time_taken_sec=result.time_taken_sec,
                weak_topics_after=result.weak_topics_after or [],
            )
            if result
            else None
        ),
    )


@router.get("/{test_id}/results", response_model=schemas.TestResultResponse)
def get_results(test_id: int, db: Session = Depends(get_db)):
    result = db.query(models.TestResult).filter(models.TestResult.test_id == test_id).first()
    if result is None:
        raise HTTPException(status_code=404, detail="Test not completed yet")
    return schemas.TestResultResponse(
        test_id=test_id,
        score=result.score,
        time_taken_sec=result.time_taken_sec,
        weak_topics_after=result.weak_topics_after or [],
    )
