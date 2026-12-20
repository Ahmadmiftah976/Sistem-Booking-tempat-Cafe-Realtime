"""Retry with exponential backoff, fallback, and structured JSON logs (Materi 8)."""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from app.business_logic.ai_evaluator import GradingSummary, IAIEvaluator

logger = logging.getLogger("cafeseat.retry")
DEFAULT_RETRY_LOG_PATH = Path(__file__).resolve().parents[3] / "logs" / "retry_fallback.jsonl"


class TransientServiceError(RuntimeError):
    """Represents transient upstream failures (e.g. timeout or HTTP 503)."""

    def __init__(self, message: str, status_code: int | None = 503) -> None:
        super().__init__(message)
        self.status_code = status_code


def is_transient_error(exc: BaseException) -> bool:
    if isinstance(exc, (TimeoutError, ConnectionError, TransientServiceError)):
        return True
    status_code = getattr(exc, "status_code", None)
    return status_code in {408, 429, 502, 503, 504}


def emit_retry_log(
    *,
    service_name: str,
    attempt_number: int,
    attempt_status: str,
    error_info: str | None,
    fallback_activated: bool,
    log_file_path: Path | None = DEFAULT_RETRY_LOG_PATH,
) -> dict[str, Any]:
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service_name": service_name,
        "attempt_number": attempt_number,
        "attempt_status": attempt_status,
        "error_info": error_info,
        "fallback_activated": fallback_activated,
    }
    serialized = json.dumps(record, ensure_ascii=False)
    logger.info(serialized)
    if log_file_path is not None:
        try:
            log_file_path.parent.mkdir(parents=True, exist_ok=True)
            with log_file_path.open("a", encoding="utf-8") as handle:
                handle.write(serialized + "\n")
        except OSError:
            logger.warning("Failed to append structured retry log to %s", log_file_path)
    return record


class ResilientAIEvaluator:
    """Executes an IAIEvaluator with max 3 retries, exponential backoff, and fallback."""

    def __init__(
        self,
        evaluator: IAIEvaluator,
        *,
        max_retries: int = 3,
        delays: tuple[float, ...] = (1.0, 2.0, 4.0),
        sleep_fn: Callable[[float], None] = time.sleep,
        service_name: str = "ai_evaluator",
        log_file_path: Path | None = DEFAULT_RETRY_LOG_PATH,
    ) -> None:
        self.evaluator = evaluator
        self.max_retries = max_retries
        self.delays = delays
        self.sleep_fn = sleep_fn
        self.service_name = service_name
        self.log_file_path = log_file_path

    def evaluate_with_fallback(self, review_text: str) -> dict[str, Any]:
        logs: list[dict[str, Any]] = []
        last_error: str | None = None

        for attempt in range(1, self.max_retries + 2):  # 1 initial + up to 3 retries
            try:
                summary = self.evaluator.evaluate(review_text)
                validated = GradingSummary.model_validate(summary.model_dump())
                logs.append(
                    emit_retry_log(
                        service_name=self.service_name,
                        attempt_number=attempt,
                        attempt_status="success",
                        error_info=None,
                        fallback_activated=False,
                        log_file_path=self.log_file_path,
                    )
                )
                return {
                    "summary": validated.model_dump(),
                    "source": "primary",
                    "is_simulation": True,
                    "attempts": attempt,
                    "retry_logs": logs,
                }
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if not is_transient_error(exc):
                    logs.append(
                        emit_retry_log(
                            service_name=self.service_name,
                            attempt_number=attempt,
                            attempt_status="permanent_error",
                            error_info=last_error,
                            fallback_activated=False,
                            log_file_path=self.log_file_path,
                        )
                    )
                    raise

                will_retry = attempt <= self.max_retries
                logs.append(
                    emit_retry_log(
                        service_name=self.service_name,
                        attempt_number=attempt,
                        attempt_status="transient_failure_retry" if will_retry else "transient_failure_exhausted",
                        error_info=last_error,
                        fallback_activated=not will_retry,
                        log_file_path=self.log_file_path,
                    )
                )
                if will_retry:
                    delay = self.delays[min(attempt - 1, len(self.delays) - 1)]
                    self.sleep_fn(delay)

        fallback_summary = GradingSummary(
            grade="C",
            similarity_score=0.5,
            notes="Fallback simulated evaluation used after transient evaluator retries were exhausted.",
        )
        return {
            "summary": fallback_summary.model_dump(),
            "source": "fallback",
            "is_simulation": True,
            "attempts": self.max_retries + 1,
            "retry_logs": logs,
        }
