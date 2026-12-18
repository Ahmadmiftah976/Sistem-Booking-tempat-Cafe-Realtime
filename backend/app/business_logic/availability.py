"""Availability calculations; pending payments are intentionally not blockers."""
from datetime import datetime, timezone
from uuid import UUID

from app.business_logic.booking_errors import DomainError
from app.business_logic.booking_rules import normalize_booking_window
from app.data_access.repositories.booking_repository import BookingRepository


class AvailabilityService:
    def __init__(self, repository: BookingRepository) -> None:
        self._repository = repository

    def find_available_tables(self, branch_id: UUID, start_at: datetime, end_at: datetime, guest_count: int) -> dict:
        if guest_count <= 0:
            raise DomainError(422, "INVALID_GUEST_COUNT", "guest_count must be at least one")
        start_utc, end_utc = normalize_booking_window(start_at, end_at)
        if start_utc <= datetime.now(timezone.utc):
            raise DomainError(422, "BOOKING_IN_PAST", "start_at must be in the future")
        branch = self._repository.get_branch(branch_id)
        if branch is None or not branch.is_active or not branch.organization.is_active:
            raise DomainError(404, "BRANCH_NOT_FOUND", "Branch not found")
        tables = self._repository.available_tables(branch_id, start_utc, end_utc, guest_count)
        return {
            "branch_id": branch_id,
            "start_at": start_utc,
            "end_at": end_utc,
            "guest_count": guest_count,
            "tables": tables,
        }
