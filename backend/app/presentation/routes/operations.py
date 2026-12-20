"""Branch-scoped staff actions and owner/admin report endpoints."""
from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.business_logic.bookings import booking_out
from app.business_logic.operations import OperationsError, OperationsService
from app.data_access.database import get_session
from app.data_access.models import Booking, Branch, CafeTable
from app.data_access.repositories.operations_repository import SqlAlchemyOperationsRepository
from app.presentation.booking_schemas import BookingOut
from app.presentation.operations_schemas import BranchReportOut, OrganizationReportOut
from app.presentation.routes.auth_master_data import current_user, require_branch, require_owner

router = APIRouter(prefix="/api/v1", tags=["staff operations", "reports"])


def service(db: Session = Depends(get_session)) -> OperationsService:
    return OperationsService(SqlAlchemyOperationsRepository(db), db)


def period(start_at: datetime | None, end_at: datetime | None):
    if (start_at and start_at.tzinfo is None) or (end_at and end_at.tzinfo is None):
        raise HTTPException(422, "Report timestamps must include a timezone")
    if start_at and end_at and start_at >= end_at:
        raise HTTPException(422, "start_at must be before end_at")
    return start_at, end_at


def invoke(action):
    try:
        return action()
    except OperationsError as exc:
        raise HTTPException(exc.status, detail={"code": exc.code, "message": exc.message}) from None


@router.post("/bookings/{booking_id}/check-in", response_model=BookingOut)
def check_in(booking_id: UUID, user=Depends(current_user), db: Session = Depends(get_session), operations: OperationsService = Depends(service)):
    booking = db.get(Booking, booking_id)
    if booking is None: raise HTTPException(404, "Booking not found")
    require_branch(db, user, booking.branch_id, {"STAFF", "BRANCH_ADMIN"})
    updated = invoke(lambda: operations.check_in(booking_id))
    return booking_out(updated)


@router.post("/bookings/{booking_id}/check-out", response_model=BookingOut)
def check_out(booking_id: UUID, user=Depends(current_user), db: Session = Depends(get_session), operations: OperationsService = Depends(service)):
    booking = db.get(Booking, booking_id)
    if booking is None: raise HTTPException(404, "Booking not found")
    require_branch(db, user, booking.branch_id, {"STAFF", "BRANCH_ADMIN"})
    updated = invoke(lambda: operations.check_out(booking_id))
    return booking_out(updated)


@router.post("/tables/{table_id}/cleaning-complete")
def cleaning_complete(table_id: UUID, user=Depends(current_user), db: Session = Depends(get_session), operations: OperationsService = Depends(service)):
    table = db.get(CafeTable, table_id)
    if table is None: raise HTTPException(404, "Table not found")
    require_branch(db, user, table.branch_id, {"STAFF", "BRANCH_ADMIN"})
    updated = invoke(lambda: operations.complete_cleaning(table_id))
    return {"id": updated.id, "branch_id": updated.branch_id, "table_code": updated.table_code, "capacity": updated.capacity, "operational_status": updated.operational_status, "is_active": updated.is_active}


@router.get("/reports/branches/{branch_id}", response_model=BranchReportOut)
def branch_report(branch_id: UUID, start_at: datetime | None = Query(default=None), end_at: datetime | None = Query(default=None), local_date: date | None = Query(default=None), user=Depends(current_user), db: Session = Depends(get_session), operations: OperationsService = Depends(service)):
    require_branch(db, user, branch_id, {"BRANCH_ADMIN"})
    if local_date and (start_at or end_at): raise HTTPException(422, "Use either local_date or start_at/end_at")
    if local_date:
        branch = db.get(Branch, branch_id)
        zone = ZoneInfo(branch.timezone)
        start_at = datetime.combine(local_date, time.min, tzinfo=zone).astimezone(timezone.utc)
        end_at = datetime.combine(local_date + timedelta(days=1), time.min, tzinfo=zone).astimezone(timezone.utc)
    start, end = period(start_at, end_at)
    return operations.branch_report(branch_id, start, end)


@router.get("/reports/organizations/{organization_id}", response_model=OrganizationReportOut)
def organization_report(organization_id: UUID, start_at: datetime | None = Query(default=None), end_at: datetime | None = Query(default=None), local_date: date | None = Query(default=None), user=Depends(current_user), db: Session = Depends(get_session), operations: OperationsService = Depends(service)):
    require_owner(db, user, organization_id)
    if local_date and (start_at or end_at): raise HTTPException(422, "Use either local_date or start_at/end_at")
    start, end = period(start_at, end_at)
    return operations.organization_report(organization_id, start, end, local_date)
