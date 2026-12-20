"""Persistence adapter for staff operations and report aggregation."""
from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.data_access.models import Booking, CafeTable, MenuItem, Payment, RealtimeOutbox


class SqlAlchemyOperationsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def booking_for_update(self, booking_id: UUID) -> Booking | None:
        return self.session.scalar(select(Booking).where(Booking.id == booking_id).with_for_update())

    def table_for_update(self, table_id: UUID) -> CafeTable | None:
        return self.session.scalar(select(CafeTable).where(CafeTable.id == table_id).with_for_update())

    def add_event(self, branch_id: UUID, event: str, payload: dict) -> None:
        self.session.add(RealtimeOutbox(branch_id=branch_id, event_type=event, payload=payload))

    def booking_counts(self, branch_id: UUID, start: datetime | None, end: datetime | None) -> dict[str, int]:
        statement = select(Booking.status, func.count(Booking.id)).where(Booking.branch_id == branch_id)
        if start is not None: statement = statement.where(Booking.start_at >= start)
        if end is not None: statement = statement.where(Booking.start_at < end)
        rows = self.session.execute(statement.group_by(Booking.status)).all()
        return {str(status): int(count) for status, count in rows}

    def payment_counts(self, branch_id: UUID, start: datetime | None, end: datetime | None) -> dict[str, int]:
        statement = select(Payment.status, func.count(Payment.id)).join(Booking).where(Booking.branch_id == branch_id)
        if start is not None: statement = statement.where(Booking.start_at >= start)
        if end is not None: statement = statement.where(Booking.start_at < end)
        rows = self.session.execute(statement.group_by(Payment.status)).all()
        return {str(status): int(count) for status, count in rows}

    def tables(self, branch_id: UUID) -> list[CafeTable]:
        return list(self.session.scalars(select(CafeTable).where(CafeTable.branch_id == branch_id, CafeTable.is_active.is_(True)).order_by(CafeTable.table_code)))

    def branch_bookings(self, branch_id: UUID, start: datetime | None, end: datetime | None) -> list[Booking]:
        statement = select(Booking).options(selectinload(Booking.table)).where(Booking.branch_id == branch_id)
        if start is not None: statement = statement.where(Booking.start_at >= start)
        if end is not None: statement = statement.where(Booking.start_at < end)
        return list(self.session.scalars(statement))

    def current_table_booking_states(self, branch_id: UUID, now: datetime) -> list[tuple[UUID, str]]:
        statement = select(Booking.table_id, Booking.status).where(
            Booking.branch_id == branch_id,
            (Booking.status == "CHECKED_IN") | ((Booking.status == "CONFIRMED") & (Booking.start_at <= now) & (Booking.end_at > now)),
        )
        return list(self.session.execute(statement).all())

    def branch_ids_for_organization(self, organization_id: UUID) -> list[UUID]:
        from app.data_access.models import Branch
        return list(self.session.scalars(select(Branch.id).where(Branch.organization_id == organization_id, Branch.is_active.is_(True))))

    def branch_names(self, branch_ids: list[UUID]) -> dict[UUID, str]:
        from app.data_access.models import Branch
        return dict(self.session.execute(select(Branch.id, Branch.name).where(Branch.id.in_(branch_ids))).all()) if branch_ids else {}

    def branch_timezones(self, branch_ids: list[UUID]) -> dict[UUID, str]:
        from app.data_access.models import Branch
        return dict(self.session.execute(select(Branch.id, Branch.timezone).where(Branch.id.in_(branch_ids))).all()) if branch_ids else {}
