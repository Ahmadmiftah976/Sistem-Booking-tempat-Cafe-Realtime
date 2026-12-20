"""Contracts shared by realtime authorization and outbox publication."""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict


class RealtimeBranchAuthorizationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    branch_id: UUID


class RealtimeSessionOut(BaseModel):
    user_id: UUID


class RealtimeTicketIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ticket: str
    branch_id: UUID


class RealtimeTicketOut(BaseModel):
    ticket: str
    branch_id: UUID
    expires_at: AwareDatetime


class RealtimeTicketConsumeOut(BaseModel):
    user_id: UUID
    branch_id: UUID
    session_token: str


class RealtimeBranchAuthorizationOut(BaseModel):
    user_id: UUID
    branch_id: UUID
    access_scope: Literal["PUBLIC", "STAFF", "BRANCH_ADMIN", "OWNER"]


class RealtimeEventOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: UUID
    event: Literal[
        "TABLE_AVAILABILITY_CHANGED",
        "BOOKING_CONFIRMED",
        "BOOKING_EXPIRED",
        "BOOKING_CANCELLED",
        "CUSTOMER_CHECKED_IN",
        "CUSTOMER_CHECKED_OUT",
        "TABLE_STATUS_CHANGED",
        "MENU_CATALOG_CHANGED",
    ]
    schema_version: Literal[1] = 1
    branch_id: UUID
    table_id: UUID | None = None
    status: Literal["AVAILABLE", "RESERVED", "OCCUPIED", "CLEANING", "UNAVAILABLE"] | None = None
    start_at: AwareDatetime | None = None
    end_at: AwareDatetime | None = None
    timestamp: AwareDatetime
    refresh_required: bool = True


def utc_datetime(value: datetime) -> datetime:
    """Return an aware UTC value, rejecting database values without timezone."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("realtime timestamps must include a timezone")
    from datetime import timezone

    return value.astimezone(timezone.utc)
