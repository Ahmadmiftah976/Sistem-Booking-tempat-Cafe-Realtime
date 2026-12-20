"""Simulated AI review evaluator with Pydantic output validation (Materi 2 & 7)."""

from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel, Field


class GradingSummary(BaseModel):
    """Structured output contract for simulated customer review evaluation."""

    grade: Literal["A", "B", "C", "D"]
    similarity_score: float = Field(ge=0.0, le=1.0)
    notes: str = Field(min_length=1, max_length=500)


class IAIEvaluator(ABC):
    """Abstract evaluator interface; does not govern booking/payment validity."""

    @abstractmethod
    def evaluate(self, review_text: str) -> GradingSummary:
        """Evaluate a customer review and return a validated GradingSummary."""


class MockAIEvaluator(IAIEvaluator):
    """Deterministic simulated evaluator based on review completeness and keywords."""

    _POSITIVE = ("nyaman", "enak", "ramah", "bagus", "cepat", "mantap", "good", "great", "nice", "cozy", "clean", "bersih")
    _NEGATIVE = ("buruk", "lama", "kotor", "mahal", "kecewa", "bad", "slow", "dirty", "rude")

    def evaluate(self, review_text: str) -> GradingSummary:
        text = review_text.strip()
        if not text:
            raise ValueError("review_text must not be empty")
        lower = text.lower()
        pos_hits = sum(1 for word in self._POSITIVE if word in lower)
        neg_hits = sum(1 for word in self._NEGATIVE if word in lower)
        length_score = min(len(text) / 120.0, 0.4)
        raw_score = max(0.0, min(1.0, 0.5 + length_score + (pos_hits * 0.12) - (neg_hits * 0.18)))

        if raw_score >= 0.8:
            grade: Literal["A", "B", "C", "D"] = "A"
            notes = "Simulated evaluation: detailed and strongly positive cafe experience."
        elif raw_score >= 0.65:
            grade = "B"
            notes = "Simulated evaluation: constructive and generally favorable feedback."
        elif raw_score >= 0.45:
            grade = "C"
            notes = "Simulated evaluation: neutral or brief review; additional detail would help."
        else:
            grade = "D"
            notes = "Simulated evaluation: review flags service issues worth branch follow-up."

        return GradingSummary(
            grade=grade,
            similarity_score=round(raw_score, 2),
            notes=notes,
        )


class KeywordAIEvaluator(IAIEvaluator):
    """Second concrete implementation demonstrating OCP/LSP interchangeability."""

    def evaluate(self, review_text: str) -> GradingSummary:
        text = review_text.strip()
        if not text:
            raise ValueError("review_text must not be empty")
        words = len(text.split())
        score = round(min(1.0, max(0.2, words / 20.0)), 2)
        grade: Literal["A", "B", "C", "D"] = "A" if score >= 0.85 else "B" if score >= 0.6 else "C" if score >= 0.4 else "D"
        return GradingSummary(
            grade=grade,
            similarity_score=score,
            notes=f"Simulated keyword-density evaluation ({words} words).",
        )
