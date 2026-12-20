"""Unit tests for practical materials 1, 2, 4, 7, and 8 (no DB required)."""

import json
import pytest
from pydantic import ValidationError

from app.business_logic.ai_evaluator import (
    GradingSummary,
    IAIEvaluator,
    KeywordAIEvaluator,
    MockAIEvaluator,
)
from app.business_logic.audit_log import (
    ILogTracker,
    LogEntry,
    MemoryLogTracker,
    sanitize_endpoint,
)
from app.business_logic.booking_errors import (
    BookingStateError,
    BranchAccessDeniedError,
    DomainError,
    DuplicateBookingConflictError,
    MinimumMenuNotMetError,
    PaymentExpiredError,
    TableCapacityExceededError,
    TableNotFoundError,
    TableUnavailableError,
)
from app.business_logic.retry_fallback import ResilientAIEvaluator, TransientServiceError


class _FlakyEvaluator(IAIEvaluator):
    def __init__(self, fail_times: int) -> None:
        self.fail_times = fail_times
        self.calls = 0

    def evaluate(self, review_text: str) -> GradingSummary:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise TransientServiceError("upstream 503", status_code=503)
        return GradingSummary(grade="B", similarity_score=0.75, notes="Recovered on retry.")


class _PermanentFailEvaluator(IAIEvaluator):
    def __init__(self) -> None:
        self.calls = 0

    def evaluate(self, review_text: str) -> GradingSummary:
        self.calls += 1
        raise ValueError("invalid permanent input")


def test_log_entry_is_immutable_and_tracker_aggregates():
    entry = LogEntry("127.0.0.1", "/api/v1/branches", 200)
    with pytest.raises(AttributeError):
        entry.status_code = 500  # type: ignore[misc]

    tracker: ILogTracker = MemoryLogTracker()
    assert isinstance(tracker, MemoryLogTracker)
    tracker.record_log(entry)
    tracker.record_log(LogEntry("127.0.0.1", "/api/v1/missing", 404))
    tracker.record_log(LogEntry("10.0.0.2", "/api/v1/branches?token=secret", 200))

    freq = tracker.get_frequency_by_status()
    assert freq[200] == 2
    assert freq[404] == 1
    assert freq[500] == 0

    summary = tracker.summary()
    assert summary["total_requests"] == 3
    assert summary["unique_ip_count"] == 2
    assert summary["endpoints_by_status"][404] == ["/api/v1/missing"]
    assert all("secret" not in ep for ep in summary["endpoints_by_status"][200])
    assert sanitize_endpoint("/api/v1/auth/login?password=abc") == "/api/v1/auth/login"


def test_named_domain_exceptions_inherit_domain_error():
    errors = [
        (TableNotFoundError(), 404),
        (TableCapacityExceededError(), 422),
        (MinimumMenuNotMetError(), 422),
        (TableUnavailableError(), 409),
        (PaymentExpiredError(), 409),
        (BookingStateError(), 409),
        (BranchAccessDeniedError(), 403),
        (DuplicateBookingConflictError(), 409),
    ]
    for err, expected_status in errors:
        assert isinstance(err, DomainError)
        assert err.status_code == expected_status
        assert err.code
        assert err.message


def test_grading_summary_validation_and_interchangeable_evaluators():
    evaluators: list[IAIEvaluator] = [MockAIEvaluator(), KeywordAIEvaluator()]
    for ev in evaluators:
        result = ev.evaluate("Tempatnya sangat nyaman, kopi enak dan pelayanan ramah sekali!")
        assert isinstance(result, GradingSummary)
        assert result.grade in {"A", "B", "C", "D"}
        assert 0.0 <= result.similarity_score <= 1.0
        assert result.notes

    with pytest.raises(ValidationError):
        GradingSummary(grade="Z", similarity_score=0.5, notes="invalid")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        GradingSummary(grade="A", similarity_score=1.5, notes="out of range")


def test_retry_succeeds_on_first_attempt(tmp_path):
    delays_seen: list[float] = []
    log_path = tmp_path / "retry_fallback.jsonl"
    resilient = ResilientAIEvaluator(
        MockAIEvaluator(),
        sleep_fn=delays_seen.append,
        log_file_path=log_path,
    )
    outcome = resilient.evaluate_with_fallback("Kopi enak dan tempat bersih.")
    assert outcome["source"] == "primary"
    assert outcome["is_simulation"] is True
    assert outcome["attempts"] == 1
    assert delays_seen == []
    log_row = outcome["retry_logs"][0]
    for key in ("timestamp", "service_name", "attempt_number", "attempt_status", "error_info", "fallback_activated"):
        assert key in log_row
    json.dumps(log_row)  # must be JSON serializable
    written = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(written) == 1
    assert written[0]["attempt_status"] == "success"
    assert written[0]["fallback_activated"] is False


def test_retry_recovers_after_transient_failures(tmp_path):
    delays_seen: list[float] = []
    flaky = _FlakyEvaluator(fail_times=2)
    resilient = ResilientAIEvaluator(
        flaky,
        delays=(1.0, 2.0, 4.0),
        sleep_fn=delays_seen.append,
        log_file_path=tmp_path / "retry_fallback.jsonl",
    )
    outcome = resilient.evaluate_with_fallback("Bagus dan cepat.")
    assert outcome["source"] == "primary"
    assert outcome["attempts"] == 3
    assert delays_seen == [1.0, 2.0]
    assert flaky.calls == 3


def test_retry_exhausts_and_activates_fallback(tmp_path):
    delays_seen: list[float] = []
    log_path = tmp_path / "retry_fallback.jsonl"
    flaky = _FlakyEvaluator(fail_times=10)
    resilient = ResilientAIEvaluator(
        flaky,
        max_retries=3,
        delays=(1.0, 2.0, 4.0),
        sleep_fn=delays_seen.append,
        log_file_path=log_path,
    )
    outcome = resilient.evaluate_with_fallback("Review text.")
    assert outcome["source"] == "fallback"
    assert outcome["is_simulation"] is True
    assert outcome["attempts"] == 4
    assert delays_seen == [1.0, 2.0, 4.0]
    assert outcome["retry_logs"][-1]["fallback_activated"] is True
    written = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(written) == 4
    assert written[-1]["attempt_status"] == "transient_failure_exhausted"
    assert written[-1]["fallback_activated"] is True


def test_retry_does_not_retry_permanent_error(tmp_path):
    delays_seen: list[float] = []
    perm = _PermanentFailEvaluator()
    resilient = ResilientAIEvaluator(
        perm,
        sleep_fn=delays_seen.append,
        log_file_path=tmp_path / "retry_fallback.jsonl",
    )
    with pytest.raises(ValueError, match="invalid permanent input"):
        resilient.evaluate_with_fallback("Bad input")
    assert perm.calls == 1
    assert delays_seen == []
