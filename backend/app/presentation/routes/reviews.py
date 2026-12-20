"""Simulated AI review evaluation endpoint (Materi 7 & 8)."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.business_logic.ai_evaluator import GradingSummary, IAIEvaluator, KeywordAIEvaluator, MockAIEvaluator
from app.business_logic.retry_fallback import ResilientAIEvaluator
from app.data_access.models import User
from app.presentation.routes.auth_master_data import current_user

router = APIRouter(prefix="/api/v1/reviews", tags=["reviews"])


class ReviewEvaluateIn(BaseModel):
    review_text: str = Field(min_length=3, max_length=1000)
    booking_id: UUID | None = None
    evaluator: str = Field(default="mock", pattern="^(mock|keyword)$")


class ReviewEvaluateOut(BaseModel):
    summary: GradingSummary
    source: str
    is_simulation: bool
    attempts: int
    retry_logs: list[dict]


def get_ai_evaluator(evaluator_kind: str = "mock") -> IAIEvaluator:
    if evaluator_kind == "keyword":
        return KeywordAIEvaluator()
    return MockAIEvaluator()


@router.post("/evaluate", response_model=ReviewEvaluateOut)
def evaluate_review(
    payload: ReviewEvaluateIn,
    user: User = Depends(current_user),
):
    try:
        evaluator = get_ai_evaluator(payload.evaluator)
        resilient = ResilientAIEvaluator(evaluator)
        return resilient.evaluate_with_fallback(payload.review_text)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
