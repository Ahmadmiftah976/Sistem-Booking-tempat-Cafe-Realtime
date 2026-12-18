"""Pure booking rules shared by API services and unit tests."""
from datetime import datetime, timezone
from math import ceil

from app.business_logic.booking_errors import DomainError


BLOCKING_BOOKING_STATUSES = ("CONFIRMED", "CHECKED_IN")


def minimum_menu_quantity(capacity: int) -> int:
    if capacity < 1:
        raise ValueError("capacity must be positive")
    return ceil(capacity / 2)


def normalize_booking_window(start_at: datetime, end_at: datetime) -> tuple[datetime, datetime]:
    if start_at.tzinfo is None or start_at.utcoffset() is None:
        raise DomainError(422, "TIMEZONE_REQUIRED", "start_at must include a timezone")
    if end_at.tzinfo is None or end_at.utcoffset() is None:
        raise DomainError(422, "TIMEZONE_REQUIRED", "end_at must include a timezone")
    start_utc = start_at.astimezone(timezone.utc)
    end_utc = end_at.astimezone(timezone.utc)
    if start_utc >= end_utc:
        raise DomainError(422, "INVALID_TIME_RANGE", "start_at must be before end_at")
    return start_utc, end_utc


def overlaps(existing_start: datetime, existing_end: datetime, requested_start: datetime, requested_end: datetime) -> bool:
    return existing_start < requested_end and existing_end > requested_start
