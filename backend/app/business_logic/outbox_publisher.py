"""At-least-once transactional outbox publication to Redis Pub/Sub."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
import logging
from typing import Callable, Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.data_access.models import RealtimeOutbox
from app.data_access.repositories.outbox_repository import OutboxRepository
from app.presentation.realtime_schemas import RealtimeEventOut, utc_datetime

logger = logging.getLogger(__name__)
EVENT_CHANNEL = "cafeseat:realtime:events"
SUPPORTED_EVENTS = {
    "TABLE_AVAILABILITY_CHANGED",
    "BOOKING_CONFIRMED",
    "BOOKING_EXPIRED",
    "BOOKING_CANCELLED",
    "CUSTOMER_CHECKED_IN",
    "CUSTOMER_CHECKED_OUT",
    "TABLE_STATUS_CHANGED",
    "MENU_CATALOG_CHANGED",
}


class RedisPublisher(Protocol):
    def publish(self, channel: str, message: str) -> int: ...


@dataclass(frozen=True)
class PublishBatchResult:
    candidates: int
    published: int
    deferred: int


class OutboxPublisher:
    def __init__(
        self,
        session: Session,
        repository: OutboxRepository,
        redis_client: RedisPublisher,
        *,
        channel: str = EVENT_CHANNEL,
        clock: Callable[[], datetime] | None = None,
        retry_base_seconds: int = 2,
        retry_max_seconds: int = 300,
    ) -> None:
        if retry_base_seconds < 1 or retry_max_seconds < retry_base_seconds:
            raise ValueError("invalid outbox retry delay configuration")
        self._session = session
        self._repository = repository
        self._redis = redis_client
        self._channel = channel
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._retry_base_seconds = retry_base_seconds
        self._retry_max_seconds = retry_max_seconds

    def publish_batch(self, batch_size: int = 100) -> PublishBatchResult:
        if not 1 <= batch_size <= 1000:
            raise ValueError("batch_size must be between 1 and 1000")
        now = utc_datetime(self._clock())
        published = 0
        deferred = 0
        try:
            with self._session.begin():
                events = self._repository.claim_due(now, batch_size)
                for event in events:
                    try:
                        message = self._serialize(event)
                        # Redis Pub/Sub confirms server receipt, not durable delivery.
                        self._redis.publish(self._channel, message)
                        self._repository.mark_published(event, now)
                        published += 1
                        logger.info(
                            "outbox event published",
                            extra={"event_id": str(event.id), "event_type": event.event_type},
                        )
                    except Exception as exc:
                        retry_count = event.retry_count + 1
                        delay = min(
                            self._retry_base_seconds * (2 ** min(retry_count - 1, 16)),
                            self._retry_max_seconds,
                        )
                        self._repository.schedule_retry(
                            event, retry_count, now + timedelta(seconds=delay)
                        )
                        deferred += 1
                        logger.warning(
                            "outbox event deferred",
                            extra={
                                "event_id": str(event.id),
                                "event_type": event.event_type,
                                "retry_count": retry_count,
                                "retry_after_seconds": delay,
                                "error_type": type(exc).__name__,
                            },
                        )
            return PublishBatchResult(len(events), published, deferred)
        except Exception:
            self._session.rollback()
            logger.error("outbox batch transaction failed", extra={"error_type": "DatabaseTransactionError"})
            raise

    def _serialize(self, event: RealtimeOutbox) -> str:
        if event.event_type not in SUPPORTED_EVENTS:
            raise ValueError("unsupported outbox event type")
        if not isinstance(event.payload, dict):
            raise ValueError("outbox payload must be an object")
        payload = event.payload
        if payload.get("branch_id") is not None and str(payload["branch_id"]) != str(event.branch_id):
            raise ValueError("outbox branch does not match its payload")

        timestamp = event.created_at
        if payload.get("timestamp") is not None:
            timestamp = datetime.fromisoformat(str(payload["timestamp"]).replace("Z", "+00:00"))
        table_id = payload.get("table_id")
        start_at = end_at = None
        status = None
        if event.event_type in {"BOOKING_CONFIRMED", "BOOKING_EXPIRED"}:
            booking_value = payload.get("booking_id")
            if booking_value is None:
                raise ValueError("booking event must reference a booking")
            context = self._repository.booking_context(UUID(str(booking_value)))
            if context is None:
                raise ValueError("booking event references a missing table or booking")
            booking, table = context
            if booking.branch_id != event.branch_id or table.branch_id != event.branch_id:
                raise ValueError("booking event branch integrity check failed")
            table_id = table.id
            start_at = booking.start_at
            end_at = booking.end_at
            if event.event_type == "BOOKING_CONFIRMED":
                status = "RESERVED"
        elif event.event_type == "TABLE_AVAILABILITY_CHANGED":
            status = payload.get("status")
        elif event.event_type == "CUSTOMER_CHECKED_IN":
            status = "OCCUPIED"
        elif event.event_type == "CUSTOMER_CHECKED_OUT":
            status = "CLEANING"
        elif event.event_type == "TABLE_STATUS_CHANGED":
            raw_status = str(payload.get("status", "")).upper()
            status = "UNAVAILABLE" if payload.get("is_active") is False else {
                "ACTIVE": "AVAILABLE",
                "CLEANING": "CLEANING",
                "MAINTENANCE": "UNAVAILABLE",
            }.get(raw_status)

        envelope = RealtimeEventOut(
            event_id=event.id,
            event=event.event_type,
            schema_version=1,
            branch_id=event.branch_id,
            table_id=UUID(str(table_id)) if table_id is not None else None,
            status=status,
            start_at=utc_datetime(start_at) if start_at is not None else None,
            end_at=utc_datetime(end_at) if end_at is not None else None,
            timestamp=utc_datetime(timestamp),
            refresh_required=True,
        )
        return json.dumps(envelope.model_dump(mode="json"), separators=(",", ":"))
