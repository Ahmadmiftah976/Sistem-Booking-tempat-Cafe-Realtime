"""Availability, booking and simulated-payment endpoints."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import AwareDatetime
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.business_logic.booking_container import BookingServices, build_booking_services
from app.business_logic.bookings import booking_out
from app.config import get_settings
from app.data_access.database import get_session
from app.data_access.models import BranchMembership, Organization, User
from app.presentation.booking_schemas import (
    AvailabilityOut,
    BookingCreateIn,
    BookingOut,
    PaymentOut,
    PaymentSimulationIn,
    PaymentSimulationOut,
)
from app.presentation.routes.auth_master_data import current_user, require_branch

router = APIRouter(prefix="/api/v1", tags=["availability", "bookings", "payments"])


def get_booking_services(db: Session = Depends(get_session)) -> BookingServices:
    return build_booking_services(db)


@router.get("/branches/{branch_id}/availability", response_model=AvailabilityOut)
def get_availability(
    branch_id: UUID,
    start_at: AwareDatetime,
    end_at: AwareDatetime,
    guest_count: int = Query(gt=0, le=100),
    services: BookingServices = Depends(get_booking_services),
):
    return services.availability.find_available_tables(branch_id, start_at, end_at, guest_count)


@router.post("/bookings", status_code=201, response_model=BookingOut)
def create_booking(
    payload: BookingCreateIn,
    user: User = Depends(current_user),
    services: BookingServices = Depends(get_booking_services),
):
    return services.bookings.create(user.id, payload)


@router.get("/bookings/{booking_id}", response_model=BookingOut)
def get_booking(
    booking_id: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(get_session),
    services: BookingServices = Depends(get_booking_services),
):
    booking = services.bookings.get_booking(booking_id)
    if booking is None:
        raise HTTPException(404, "Booking not found")
    if booking.customer_id != user.id:
        membership = db.scalar(
            select(BranchMembership.role).where(
                BranchMembership.user_id == user.id,
                BranchMembership.branch_id == booking.branch_id,
            )
        )
        owns_branch = db.scalar(
            select(Organization.id).where(
                Organization.id == booking.branch.organization_id,
                Organization.owner_id == user.id,
            )
        ) is not None
        # Do not let customers enumerate booking IDs belonging to others.
        if membership not in {"STAFF", "BRANCH_ADMIN"} and not owns_branch:
            raise HTTPException(404, "Booking not found")
        require_branch(db, user, booking.branch_id, {"STAFF", "BRANCH_ADMIN"})
    return booking_out(booking)


@router.get("/me/bookings", response_model=list[BookingOut])
def list_my_bookings(
    user: User = Depends(current_user),
    services: BookingServices = Depends(get_booking_services),
):
    return services.bookings.list_customer(user.id)


@router.get("/branches/{branch_id}/bookings", response_model=list[BookingOut])
def list_branch_bookings(
    branch_id: UUID,
    limit: int = Query(default=200, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(current_user),
    db: Session = Depends(get_session),
    services: BookingServices = Depends(get_booking_services),
):
    require_branch(db, user, branch_id, {"STAFF", "BRANCH_ADMIN"})
    return services.bookings.list_branch(branch_id, limit, offset)


@router.post("/bookings/{booking_id}/payment-sessions", status_code=201, response_model=PaymentOut)
def create_payment_session(
    booking_id: UUID,
    response: Response,
    user: User = Depends(current_user),
    services: BookingServices = Depends(get_booking_services),
):
    payment, created = services.bookings.create_payment_session(booking_id, user.id)
    response.status_code = 201 if created else 200
    return payment


@router.get("/payments/{payment_id}", response_model=PaymentOut)
def get_payment(
    payment_id: UUID,
    user: User = Depends(current_user),
    services: BookingServices = Depends(get_booking_services),
):
    return services.payments.get_for_customer(payment_id, user.id)


@router.post("/payments/{payment_id}/simulate", response_model=PaymentSimulationOut)
def simulate_payment(
    payment_id: UUID,
    payload: PaymentSimulationIn,
    response: Response,
    user: User = Depends(current_user),
    services: BookingServices = Depends(get_booking_services),
):
    if get_settings().app_env.lower() not in {"development", "demo", "test"}:
        raise HTTPException(404, "Payment simulation is disabled in this environment")
    result = services.payments.simulate(payment_id, user.id, payload.outcome)
    if result["status"] in {"EXPIRED", "REJECTED"}:
        response.status_code = 409
    return result
