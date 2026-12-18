"""Simulated payment lifecycle and atomic booking confirmation."""
from datetime import datetime, timezone
from decimal import Decimal
import secrets
from typing import Callable, Literal
from uuid import UUID

from app.business_logic.booking_errors import DomainError
from app.business_logic.expiration import ExpirationService
from app.data_access.models import RealtimeOutbox
from app.data_access.repositories.booking_repository import BookingRepository


class PaymentService:
    def __init__(
        self,
        repository: BookingRepository,
        expiration: ExpirationService,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._expiration = expiration
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def simulate(self, payment_id: UUID, customer_id: UUID, outcome: Literal["SUCCESS", "FAILED"]) -> dict:
        try:
            # All confirmers acquire locks in payment -> booking -> table order.
            payment = self._repository.payment_for_update(payment_id)
            if payment is None:
                raise DomainError(404, "PAYMENT_NOT_FOUND", "Payment not found")
            booking = self._repository.booking_for_update(payment.booking_id)
            if booking is None or booking.customer_id != customer_id:
                raise DomainError(404, "PAYMENT_NOT_FOUND", "Payment not found")

            if payment.status != "PENDING":
                self._repository.commit()
                return self._result(payment, booking)

            now = self._clock()
            latest = self._repository.latest_payment(booking.id)
            if latest is None or latest.id != payment.id:
                payment.status = "REJECTED"
                self._repository.commit()
                return self._result(payment, booking)
            if payment.deadline_at <= now:
                self._repository.rollback()
                self._expiration.expire_payment_if_due(payment_id, now=now)
                current_payment = self._repository.payment_with_booking(payment_id)
                return self._result(current_payment, current_payment.booking)
            if booking.status != "PENDING_PAYMENT":
                payment.status = "REJECTED"
                self._repository.commit()
                return self._result(payment, booking)
            if outcome == "FAILED":
                payment.status = "FAILED"
                self._repository.commit()
                return self._result(payment, booking)

            table = self._repository.table_for_update(booking.table_id)
            branch = self._repository.get_branch(booking.branch_id)
            menus = self._repository.get_menus([item.menu_item_id for item in booking.items])
            menu_map = {menu.id: menu for menu in menus}
            quantity = sum(item.quantity for item in booking.items)
            valid_catalog = len(menu_map) == len({item.menu_item_id for item in booking.items}) and all(
                menu.branch_id == booking.branch_id and menu.is_available for menu in menus
            )
            snapshot_total = sum(
                (item.unit_price * item.quantity for item in booking.items),
                start=Decimal("0.00"),
            )
            if (
                table is None
                or table.branch_id != booking.branch_id
                or not table.is_active
                or table.operational_status != "ACTIVE"
                or branch is None
                or not branch.is_active
                or not branch.organization.is_active
                or booking.guest_count > table.capacity
                or quantity < ((table.capacity + 1) // 2)
                or payment.amount != snapshot_total
                or not valid_catalog
                or self._repository.has_overlap(table.id, booking.start_at, booking.end_at, exclude_booking_id=booking.id)
            ):
                payment.status = "REJECTED"
                booking.status = "REJECTED"
                self._repository.commit()
                return self._result(payment, booking)

            payment.status = "SUCCESS"
            payment.paid_at = now
            payment.transaction_reference = "SIM-" + secrets.token_hex(18).upper()
            booking.status = "CONFIRMED"
            self._repository.add(
                RealtimeOutbox(
                    branch_id=booking.branch_id,
                    event_type="BOOKING_CONFIRMED",
                    payload={
                        "booking_id": str(booking.id),
                        "table_id": str(booking.table_id),
                        "branch_id": str(booking.branch_id),
                        "booking_code": booking.booking_code,
                        "timestamp": now.isoformat(),
                    },
                )
            )
            self._repository.commit()
            return self._result(payment, booking)
        except BaseException:
            self._repository.rollback()
            raise

    def get_for_customer(self, payment_id: UUID, customer_id: UUID):
        self._expiration.expire_for_payment_id(payment_id)
        payment = self._repository.payment_with_booking(payment_id)
        if payment is None or payment.booking.customer_id != customer_id:
            raise DomainError(404, "PAYMENT_NOT_FOUND", "Payment not found")
        return payment

    @staticmethod
    def _result(payment, booking) -> dict:
        return {
            "id": payment.id,
            "booking_id": payment.booking_id,
            "amount": payment.amount,
            "attempt_number": payment.attempt_number,
            "method": payment.method,
            "status": payment.status,
            "deadline_at": payment.deadline_at,
            "paid_at": payment.paid_at,
            "transaction_reference": payment.transaction_reference,
            "booking_status": booking.status,
        }
