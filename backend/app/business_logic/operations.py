"""Transactional staff transitions and database-backed report calculations."""
from datetime import date, datetime, time, timedelta, timezone
from typing import Protocol
from uuid import UUID
from zoneinfo import ZoneInfo

from app.data_access.models import Booking


class OperationsRepository(Protocol):
    def booking_for_update(self, booking_id: UUID) -> Booking | None: ...
    def table_for_update(self, table_id: UUID): ...
    def add_event(self, branch_id: UUID, event: str, payload: dict) -> None: ...
    def booking_counts(self, branch_id: UUID, start: datetime | None, end: datetime | None) -> dict[str, int]: ...
    def payment_counts(self, branch_id: UUID, start: datetime | None, end: datetime | None) -> dict[str, int]: ...
    def tables(self, branch_id: UUID) -> list: ...
    def branch_bookings(self, branch_id: UUID, start: datetime | None, end: datetime | None) -> list[Booking]: ...
    def current_table_booking_states(self, branch_id: UUID, now: datetime) -> list[tuple[UUID, str]]: ...
    def branch_ids_for_organization(self, organization_id: UUID) -> list[UUID]: ...
    def branch_names(self, branch_ids: list[UUID]) -> dict[UUID, str]: ...
    def branch_timezones(self, branch_ids: list[UUID]) -> dict[UUID, str]: ...


class OperationsError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


class OperationsService:
    def __init__(self, repository: OperationsRepository, session):
        self.repository, self.session = repository, session

    def check_in(self, booking_id: UUID) -> Booking:
        booking = self.repository.booking_for_update(booking_id)
        if booking is None: raise OperationsError(404, "BOOKING_NOT_FOUND", "Booking not found")
        if booking.status != "CONFIRMED": raise OperationsError(409, "BOOKING_NOT_CHECKIN_ELIGIBLE", "Only confirmed bookings can check in")
        booking.status = "CHECKED_IN"
        self.repository.add_event(booking.branch_id, "CUSTOMER_CHECKED_IN", {"booking_id": str(booking.id), "table_id": str(booking.table_id), "branch_id": str(booking.branch_id)})
        self._commit()
        return booking

    def check_out(self, booking_id: UUID) -> Booking:
        booking = self.repository.booking_for_update(booking_id)
        if booking is None: raise OperationsError(404, "BOOKING_NOT_FOUND", "Booking not found")
        if booking.status != "CHECKED_IN": raise OperationsError(409, "BOOKING_NOT_CHECKOUT_ELIGIBLE", "Only checked-in bookings can check out")
        table = self.repository.table_for_update(booking.table_id)
        if table is None or table.branch_id != booking.branch_id: raise OperationsError(409, "BOOKING_TABLE_INVALID", "Booking table is unavailable")
        if table.operational_status == "MAINTENANCE": raise OperationsError(409, "TABLE_IN_MAINTENANCE", "A maintenance table cannot enter cleaning")
        booking.status = "COMPLETED"
        table.operational_status = "CLEANING"
        payload = {"booking_id": str(booking.id), "table_id": str(table.id), "branch_id": str(booking.branch_id)}
        self.repository.add_event(booking.branch_id, "CUSTOMER_CHECKED_OUT", payload)
        self.repository.add_event(booking.branch_id, "TABLE_STATUS_CHANGED", {**payload, "status": "CLEANING"})
        self._commit()
        return booking

    def complete_cleaning(self, table_id: UUID) -> dict:
        table = self.repository.table_for_update(table_id)
        if table is None: raise OperationsError(404, "TABLE_NOT_FOUND", "Table not found")
        if not table.is_active: raise OperationsError(409, "TABLE_INACTIVE", "Inactive table cannot be marked ready")
        if table.operational_status != "CLEANING": raise OperationsError(409, "TABLE_NOT_CLEANING", "Only a table in cleaning can be marked ready")
        table.operational_status = "ACTIVE"
        self.repository.add_event(table.branch_id, "TABLE_STATUS_CHANGED", {"table_id": str(table.id), "branch_id": str(table.branch_id), "status": "ACTIVE"})
        self._commit()
        return table

    def branch_report(self, branch_id: UUID, start: datetime | None, end: datetime | None) -> dict:
        bookings = self.repository.booking_counts(branch_id, start, end)
        payments = self.repository.payment_counts(branch_id, start, end)
        tables = self.repository.tables(branch_id)
        now = datetime.now(timezone.utc)
        states = self.repository.current_table_booking_states(branch_id, now)
        occupied_ids = {table_id for table_id, status in states if status == "CHECKED_IN"}
        reserved_ids = {table_id for table_id, status in states if status == "CONFIRMED"}
        snapshot = {"available": 0, "reserved": 0, "occupied": 0, "cleaning": 0, "unavailable": 0}
        for table in tables:
            if not table.is_active or table.operational_status == "MAINTENANCE": key = "unavailable"
            elif table.operational_status == "CLEANING": key = "cleaning"
            elif table.id in occupied_ids: key = "occupied"
            elif table.id in reserved_ids: key = "reserved"
            else: key = "available"
            snapshot[key] += 1
        return {"branch_id": branch_id, "period": {"start_at": start, "end_at": end}, "booking_counts": bookings, "payment_counts": payments, "table_snapshot": snapshot, "metric_definitions": {"booking_counts": "Bookings with start_at in the requested period, grouped by current backend status.", "payment_counts": "Payment attempts attached to bookings with start_at in the requested period, grouped by current status; amounts are simulated only.", "table_snapshot": "Current operational state and current checked-in/active confirmed booking state at report generation time."}}

    def organization_report(self, organization_id: UUID, start: datetime | None, end: datetime | None, local_date: date | None = None) -> dict:
        ids = self.repository.branch_ids_for_organization(organization_id)
        names = self.repository.branch_names(ids)
        zones = self.repository.branch_timezones(ids)
        reports = []
        for branch_id in ids:
            branch_start, branch_end = start, end
            if local_date:
                zone = ZoneInfo(zones[branch_id])
                branch_start = datetime.combine(local_date, time.min, tzinfo=zone).astimezone(timezone.utc)
                branch_end = datetime.combine(local_date + timedelta(days=1), time.min, tzinfo=zone).astimezone(timezone.utc)
            reports.append(self.branch_report(branch_id, branch_start, branch_end))
        booking_totals: dict[str, int] = {}
        payment_totals: dict[str, int] = {}
        table_totals = {"available": 0, "reserved": 0, "occupied": 0, "cleaning": 0, "unavailable": 0}
        for report in reports:
            for status, count in report["booking_counts"].items(): booking_totals[status] = booking_totals.get(status, 0) + count
            for status, count in report["payment_counts"].items(): payment_totals[status] = payment_totals.get(status, 0) + count
            for status, count in report["table_snapshot"].items(): table_totals[status] += count
        return {"organization_id": organization_id, "period": {"start_at": start, "end_at": end, "local_date": local_date}, "booking_counts": booking_totals, "payment_counts": payment_totals, "table_snapshot": table_totals, "branches": [{"branch_id": report["branch_id"], "branch_name": names.get(report["branch_id"], "Branch"), "booking_counts": report["booking_counts"], "payment_counts": report["payment_counts"], "table_snapshot": report["table_snapshot"]} for report in reports], "metric_definitions": reports[0]["metric_definitions"] if reports else {"booking_counts": "Bookings with start_at in the requested period, grouped by current backend status.", "payment_counts": "Payment attempts for those bookings, grouped by current status; amounts are simulated only.", "table_snapshot": "Current operational state and active booking state at report generation time."}}

    def _commit(self):
        try: self.session.commit()
        except BaseException:
            self.session.rollback()
            raise
