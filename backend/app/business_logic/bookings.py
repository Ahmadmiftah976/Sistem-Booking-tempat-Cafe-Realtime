"""Booking and payment-session orchestration."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import secrets
from typing import Callable
from uuid import UUID, uuid4

from app.business_logic.availability import AvailabilityService
from app.business_logic.booking_errors import DomainError
from app.business_logic.booking_rules import minimum_menu_quantity, normalize_booking_window
from app.business_logic.expiration import ExpirationService
from app.config import Settings
from app.data_access.models import Booking, BookingItem, Payment
from app.data_access.repositories.booking_repository import BookingRepository


def _payment_out(payment: Payment | None) -> dict | None:
    if payment is None:
        return None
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
    }


def booking_out(booking: Booking) -> dict:
    items = [
        {
            "menu_item_id": item.menu_item_id,
            "menu_name": item.menu_item.name,
            "quantity": item.quantity,
            "unit_price": item.unit_price,
            "line_total": item.unit_price * item.quantity,
        }
        for item in booking.items
    ]
    payment = max(booking.payments, key=lambda item: item.attempt_number, default=None)
    total_quantity = sum(item["quantity"] for item in items)
    total_amount = sum((item["line_total"] for item in items), Decimal("0.00"))
    return {
        "id": booking.id,
        "booking_code": booking.booking_code,
        "customer_id": booking.customer_id,
        "branch_id": booking.branch_id,
        "table_id": booking.table_id,
        "guest_count": booking.guest_count,
        "start_at": booking.start_at,
        "end_at": booking.end_at,
        "status": booking.status,
        "minimum_menu": minimum_menu_quantity(booking.table.capacity),
        "total_menu_quantity": total_quantity,
        "total_amount": total_amount,
        "items": items,
        "payment": _payment_out(payment),
        "created_at": booking.created_at,
    }


class BookingService:
    def __init__(
        self,
        repository: BookingRepository,
        availability: AvailabilityService,
        expiration: ExpirationService,
        settings: Settings,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._availability = availability
        self._expiration = expiration
        self._settings = settings
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def create(self, customer_id: UUID, payload) -> dict:
        start_at, end_at = normalize_booking_window(payload.start_at, payload.end_at)
        now = self._clock()
        if start_at <= now:
            raise DomainError(422, "BOOKING_IN_PAST", "start_at must be in the future")
        branch = self._repository.get_branch(payload.branch_id)
        if branch is None or not branch.is_active or not branch.organization.is_active:
            raise DomainError(404, "BRANCH_NOT_FOUND", "Branch not found")
        table = self._repository.get_table(payload.table_id)
        if table is None or table.branch_id != branch.id:
            raise DomainError(422, "TABLE_BRANCH_MISMATCH", "Table must belong to the selected branch")
        if not table.is_active or table.operational_status != "ACTIVE":
            raise DomainError(409, "TABLE_UNAVAILABLE", "Table is inactive or not operational")
        if payload.guest_count > table.capacity:
            raise DomainError(422, "CAPACITY_EXCEEDED", "guest_count exceeds table capacity")
        available = self._availability.find_available_tables(branch.id, start_at, end_at, payload.guest_count)
        if all(candidate.id != table.id for candidate in available["tables"]):
            raise DomainError(409, "TABLE_SLOT_UNAVAILABLE", "Table is not available for this time range")

        quantities = Counter()
        for selection in payload.items:
            quantities[selection.menu_item_id] += selection.quantity
        menus = self._repository.get_menus(list(quantities))
        menus_by_id = {menu.id: menu for menu in menus}
        if len(menus_by_id) != len(quantities):
            raise DomainError(404, "MENU_NOT_FOUND", "One or more menu items were not found")
        for menu in menus:
            if menu.branch_id != branch.id:
                raise DomainError(422, "MENU_BRANCH_MISMATCH", "All menu items must belong to the booking branch")
            if not menu.is_available:
                raise DomainError(422, "MENU_UNAVAILABLE", "One or more menu items are unavailable")

        total_quantity = sum(quantities.values())
        required_quantity = minimum_menu_quantity(table.capacity)
        if total_quantity < required_quantity:
            raise DomainError(422, "MINIMUM_MENU_NOT_MET", f"At least {required_quantity} menu units are required")

        total = sum((menus_by_id[menu_id].price * quantity for menu_id, quantity in quantities.items()), Decimal("0.00"))
        booking = Booking(
            booking_code=f"CS-{now:%Y%m%d}-{uuid4().hex[:12].upper()}",
            customer_id=customer_id,
            branch_id=branch.id,
            table_id=table.id,
            guest_count=payload.guest_count,
            start_at=start_at,
            end_at=end_at,
            status="PENDING_PAYMENT",
        )
        self._repository.add(booking)
        try:
            self._repository.flush()
            for menu_id, quantity in quantities.items():
                self._repository.add(
                    BookingItem(
                        booking_id=booking.id,
                        menu_item_id=menu_id,
                        quantity=quantity,
                        unit_price=menus_by_id[menu_id].price,
                    )
                )
            deadline = now + timedelta(minutes=self._settings.payment_session_duration_minutes)
            payment = Payment(booking_id=booking.id, amount=total, method="SIMULATED", deadline_at=deadline, status="PENDING")
            self._repository.add(payment)
            self._repository.commit()
        except BaseException:
            self._repository.rollback()
            raise
        created = self._repository.get_booking(booking.id)
        return booking_out(created)

    def create_payment_session(self, booking_id: UUID, customer_id: UUID) -> tuple[dict, bool]:
        self._expiration.expire_for_booking(booking_id)
        try:
            booking = self._repository.booking_for_update(booking_id)
            if booking is None or booking.customer_id != customer_id:
                raise DomainError(404, "BOOKING_NOT_FOUND", "Booking not found")
            if booking.status != "PENDING_PAYMENT":
                raise DomainError(409, "BOOKING_NOT_PENDING", "Booking is not awaiting payment")
            latest = self._repository.latest_payment(booking.id)
            if latest and latest.status == "PENDING":
                self._repository.commit()
                return _payment_out(latest), False
            if latest and latest.deadline_at <= self._clock():
                booking.status = "EXPIRED"
                self._repository.commit()
                raise DomainError(409, "PAYMENT_EXPIRED", "The payment session has expired")
            count = self._repository.payment_attempt_count(booking.id)
            limit = self._settings.payment_max_attempts
            if limit is not None and count >= limit:
                self._repository.commit()
                raise DomainError(409, "PAYMENT_ATTEMPTS_EXHAUSTED", "Payment attempt limit reached")
            payment = Payment(
                booking_id=booking.id,
                amount=self._booking_total(booking),
                attempt_number=count + 1,
                method="SIMULATED",
                deadline_at=self._clock() + timedelta(minutes=self._settings.payment_session_duration_minutes),
                status="PENDING",
            )
            self._repository.add(payment)
            self._repository.commit()
            return _payment_out(payment), True
        except DomainError:
            if self._repository.in_transaction():
                self._repository.rollback()
            raise
        except BaseException:
            self._repository.rollback()
            raise

    @staticmethod
    def _booking_total(booking: Booking) -> Decimal:
        return sum((item.unit_price * item.quantity for item in booking.items), Decimal("0.00"))

    def get_booking(self, booking_id: UUID) -> Booking | None:
        self._expiration.expire_for_booking(booking_id)
        return self._repository.get_booking(booking_id)

    def list_customer(self, customer_id: UUID) -> list[dict]:
        bookings = self._repository.list_customer_bookings(customer_id)
        for booking in bookings:
            self._expiration.expire_for_booking(booking.id)
        bookings = self._repository.list_customer_bookings(customer_id)
        return [booking_out(booking) for booking in bookings]

    def list_branch(self, branch_id: UUID, limit: int = 200, offset: int = 0) -> list[dict]:
        bookings = self._repository.list_branch_bookings(branch_id, limit, offset)
        for booking in bookings:
            self._expiration.expire_for_booking(booking.id)
        return [booking_out(booking) for booking in self._repository.list_branch_bookings(branch_id, limit, offset)]
