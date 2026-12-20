"""SQLAlchemy persistence adapter for availability, booking and payment services."""
from datetime import datetime
from typing import Protocol
from uuid import UUID

from sqlalchemy import exists, func, not_, select
from sqlalchemy.orm import Session, selectinload

from app.data_access.models import (
    Booking,
    BookingItem,
    Branch,
    CafeTable,
    MenuItem,
    Payment,
)


class BookingRepository(Protocol):
    def get_branch(self, branch_id: UUID) -> Branch | None: ...
    def get_table(self, table_id: UUID) -> CafeTable | None: ...
    def get_menus(self, menu_ids: list[UUID]) -> list[MenuItem]: ...
    def available_tables(self, branch_id: UUID, start_at: datetime, end_at: datetime, guest_count: int) -> list[CafeTable]: ...
    def booking_for_update(self, booking_id: UUID) -> Booking | None: ...
    def payment_for_update(self, payment_id: UUID, *, skip_locked: bool = False) -> Payment | None: ...
    def payment_attempt_count(self, booking_id: UUID) -> int: ...
    def table_for_update(self, table_id: UUID) -> CafeTable | None: ...
    def latest_payment(self, booking_id: UUID) -> Payment | None: ...
    def get_booking(self, booking_id: UUID) -> Booking | None: ...
    def list_customer_bookings(self, customer_id: UUID, limit: int = 100) -> list[Booking]: ...
    def list_branch_bookings(self, branch_id: UUID, limit: int = 200, offset: int = 0) -> list[Booking]: ...
    def expired_latest_payment_ids(self, now: datetime, limit: int) -> list[UUID]: ...
    def has_overlap(self, table_id: UUID, start_at: datetime, end_at: datetime, *, exclude_booking_id: UUID | None = None) -> bool: ...
    def add(self, instance: object) -> None: ...
    def flush(self) -> None: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
    def in_transaction(self) -> bool: ...


class SqlAlchemyBookingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_branch(self, branch_id: UUID) -> Branch | None:
        return self._session.scalar(
            select(Branch).options(selectinload(Branch.organization)).where(Branch.id == branch_id)
        )

    def get_table(self, table_id: UUID) -> CafeTable | None:
        return self._session.get(CafeTable, table_id)

    def get_menus(self, menu_ids: list[UUID]) -> list[MenuItem]:
        if not menu_ids:
            return []
        return list(self._session.scalars(select(MenuItem).where(MenuItem.id.in_(set(menu_ids)))))

    def available_tables(self, branch_id: UUID, start_at: datetime, end_at: datetime, guest_count: int) -> list[CafeTable]:
        conflict = exists(
            select(Booking.id).where(
                Booking.table_id == CafeTable.id,
                Booking.branch_id == branch_id,
                Booking.status.in_(("CONFIRMED", "CHECKED_IN")),
                Booking.start_at < end_at,
                Booking.end_at > start_at,
            )
        )
        statement = (
            select(CafeTable)
            .where(
                CafeTable.branch_id == branch_id,
                CafeTable.is_active.is_(True),
                CafeTable.operational_status == "ACTIVE",
                CafeTable.capacity >= guest_count,
                not_(conflict),
            )
            .order_by(CafeTable.capacity, CafeTable.table_code)
        )
        return list(self._session.scalars(statement))

    def booking_for_update(self, booking_id: UUID) -> Booking | None:
        return self._session.scalar(
            select(Booking).where(Booking.id == booking_id).with_for_update()
        )

    def booking_with_details(self, booking_id: UUID) -> Booking | None:
        return self._session.scalar(
            select(Booking)
            .options(selectinload(Booking.items).selectinload(BookingItem.menu_item), selectinload(Booking.payments))
            .where(Booking.id == booking_id)
        )

    def payment_for_update(self, payment_id: UUID, *, skip_locked: bool = False) -> Payment | None:
        return self._session.scalar(
            select(Payment).where(Payment.id == payment_id).with_for_update(skip_locked=skip_locked)
        )

    def payment_with_booking(self, payment_id: UUID) -> Payment | None:
        return self._session.scalar(
            select(Payment)
            .options(selectinload(Payment.booking))
            .where(Payment.id == payment_id)
        )

    def payment_attempt_count(self, booking_id: UUID) -> int:
        return int(self._session.scalar(select(func.count(Payment.id)).where(Payment.booking_id == booking_id)) or 0)

    def table_for_update(self, table_id: UUID) -> CafeTable | None:
        return self._session.scalar(
            select(CafeTable).where(CafeTable.id == table_id).with_for_update()
        )

    def latest_payment(self, booking_id: UUID) -> Payment | None:
        return self._session.scalar(
            select(Payment)
            .where(Payment.booking_id == booking_id)
            .order_by(Payment.attempt_number.desc())
            .limit(1)
        )

    def has_overlap(self, table_id: UUID, start_at: datetime, end_at: datetime, *, exclude_booking_id: UUID | None = None) -> bool:
        statement = select(Booking.id).where(
            Booking.table_id == table_id,
            Booking.status.in_(("CONFIRMED", "CHECKED_IN")),
            Booking.start_at < end_at,
            Booking.end_at > start_at,
        )
        if exclude_booking_id is not None:
            statement = statement.where(Booking.id != exclude_booking_id)
        return self._session.scalar(statement.limit(1)) is not None

    def get_booking(self, booking_id: UUID) -> Booking | None:
        return self.booking_with_details(booking_id)

    def list_customer_bookings(self, customer_id: UUID, limit: int = 100) -> list[Booking]:
        return list(
            self._session.scalars(
                select(Booking)
                .options(selectinload(Booking.items), selectinload(Booking.payments))
                .where(Booking.customer_id == customer_id)
                .order_by(Booking.created_at.desc())
                .limit(limit)
            )
        )

    def list_branch_bookings(self, branch_id: UUID, limit: int = 200, offset: int = 0) -> list[Booking]:
        return list(
            self._session.scalars(
                select(Booking)
                .options(selectinload(Booking.items), selectinload(Booking.payments))
                .where(Booking.branch_id == branch_id)
                .order_by(Booking.start_at.desc())
                .limit(limit)
                .offset(offset)
            )
        )

    def expired_latest_payment_ids(self, now: datetime, limit: int) -> list[UUID]:
        latest_id = (
            select(Payment.id)
            .where(Payment.booking_id == Booking.id)
            .order_by(Payment.attempt_number.desc())
            .limit(1)
            .correlate(Booking)
            .scalar_subquery()
        )
        statement = (
            select(Payment.id)
            .join(Booking, Booking.id == Payment.booking_id)
            .where(
                Booking.status == "PENDING_PAYMENT",
                Payment.id == latest_id,
                Payment.deadline_at <= now,
                Payment.status.in_(("PENDING", "FAILED")),
            )
            .order_by(Payment.deadline_at, Payment.id)
            .limit(limit)
        )
        return list(self._session.scalars(statement))

    def add(self, instance: object) -> None:
        self._session.add(instance)

    def flush(self) -> None:
        self._session.flush()

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def in_transaction(self) -> bool:
        return self._session.in_transaction()
