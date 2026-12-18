"""Idempotent expiration processor; safe for multiple independent workers."""
import logging
from datetime import datetime, timezone
from typing import Callable
from uuid import UUID

from app.data_access.models import Booking, Payment, RealtimeOutbox
from app.data_access.repositories.booking_repository import BookingRepository

logger = logging.getLogger(__name__)


class ExpirationService:
    def __init__(self, repository: BookingRepository, clock: Callable[[], datetime] | None = None) -> None:
        self._repository = repository
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def expire_payment_if_due(self, payment_id: UUID, *, now: datetime | None = None) -> bool:
        current = now or self._clock()
        try:
            payment = self._repository.payment_for_update(payment_id, skip_locked=True)
            if payment is None:
                return False
            booking = self._repository.booking_for_update(payment.booking_id)
            if booking is None or booking.status != "PENDING_PAYMENT":
                self._repository.commit()
                return False
            latest = self._repository.latest_payment(booking.id)
            if latest is None or latest.id != payment.id or payment.deadline_at > current:
                self._repository.commit()
                return False
            if payment.status not in {"PENDING", "FAILED"}:
                self._repository.commit()
                return False
            if payment.status == "PENDING":
                payment.status = "EXPIRED"
            booking.status = "EXPIRED"
            self._repository.add(
                RealtimeOutbox(
                    branch_id=booking.branch_id,
                    event_type="BOOKING_EXPIRED",
                    payload={
                        "booking_id": str(booking.id),
                        "payment_id": str(payment.id),
                        "timestamp": current.isoformat(),
                    },
                )
            )
            self._repository.commit()
            return True
        except BaseException:
            self._repository.rollback()
            raise

    def expire_for_booking(self, booking_id: UUID, *, now: datetime | None = None) -> bool:
        latest = self._repository.latest_payment(booking_id)
        current = now or self._clock()
        if latest is None or latest.deadline_at > current or latest.status not in {"PENDING", "FAILED"}:
            return False
        return self.expire_payment_if_due(latest.id, now=current)

    def expire_for_payment_id(self, payment_id: UUID, *, now: datetime | None = None) -> bool:
        payment = self._repository.payment_with_booking(payment_id)
        current = now or self._clock()
        if payment is None or payment.deadline_at > current:
            return False
        return self.expire_payment_if_due(payment_id, now=current)

    def process_due(self, batch_size: int = 100) -> int:
        if batch_size < 1 or batch_size > 1000:
            raise ValueError("batch_size must be between 1 and 1000")
        current = self._clock()
        candidate_ids = self._repository.expired_latest_payment_ids(current, batch_size)
        expired = sum(self.expire_payment_if_due(payment_id, now=current) for payment_id in candidate_ids)
        logger.info("payment expiration batch completed", extra={"processed": expired, "candidates": len(candidate_ids)})
        return expired
