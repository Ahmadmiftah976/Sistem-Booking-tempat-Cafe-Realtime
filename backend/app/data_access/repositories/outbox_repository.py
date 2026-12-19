"""Persistence adapter for safely claiming and updating realtime outbox rows."""
from datetime import datetime
from typing import Protocol
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.data_access.models import Booking, CafeTable, RealtimeOutbox


class OutboxRepository(Protocol):
    def claim_due(self, now: datetime, limit: int) -> list[RealtimeOutbox]: ...
    def booking_context(self, booking_id: UUID) -> tuple[Booking, CafeTable] | None: ...
    def mark_published(self, event: RealtimeOutbox, published_at: datetime) -> None: ...
    def schedule_retry(self, event: RealtimeOutbox, retry_count: int, next_attempt_at: datetime) -> None: ...


class SqlAlchemyOutboxRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def claim_due(self, now: datetime, limit: int) -> list[RealtimeOutbox]:
        statement = (
            select(RealtimeOutbox)
            .where(
                RealtimeOutbox.published_at.is_(None),
                or_(RealtimeOutbox.next_attempt_at.is_(None), RealtimeOutbox.next_attempt_at <= now),
            )
            .order_by(RealtimeOutbox.created_at, RealtimeOutbox.id)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        return list(self._session.scalars(statement))

    def booking_context(self, booking_id: UUID) -> tuple[Booking, CafeTable] | None:
        booking = self._session.get(Booking, booking_id)
        if booking is None:
            return None
        table = self._session.get(CafeTable, booking.table_id)
        if table is None:
            return None
        return booking, table

    @staticmethod
    def mark_published(event: RealtimeOutbox, published_at: datetime) -> None:
        event.published_at = published_at
        event.next_attempt_at = None

    @staticmethod
    def schedule_retry(event: RealtimeOutbox, retry_count: int, next_attempt_at: datetime) -> None:
        event.retry_count = retry_count
        event.next_attempt_at = next_attempt_at
