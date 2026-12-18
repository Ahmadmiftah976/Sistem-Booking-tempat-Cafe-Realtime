"""Composition root for booking-domain services."""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.business_logic.availability import AvailabilityService
from app.business_logic.bookings import BookingService
from app.business_logic.expiration import ExpirationService
from app.business_logic.payments import PaymentService
from app.config import Settings, get_settings
from app.data_access.repositories.booking_repository import SqlAlchemyBookingRepository


@dataclass(frozen=True)
class BookingServices:
    availability: AvailabilityService
    bookings: BookingService
    payments: PaymentService
    expiration: ExpirationService


def build_booking_services(session: Session, settings: Settings | None = None) -> BookingServices:
    repository = SqlAlchemyBookingRepository(session)
    expiration = ExpirationService(repository)
    availability = AvailabilityService(repository)
    configured = settings or get_settings()
    return BookingServices(
        availability=availability,
        bookings=BookingService(repository, availability, expiration, configured),
        payments=PaymentService(repository, expiration),
        expiration=expiration,
    )
