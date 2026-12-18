"""Pydantic contracts for booking, availability and simulated payments."""
from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class MenuSelectionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    menu_item_id: UUID
    quantity: int = Field(gt=0, le=100)


class BookingCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    branch_id: UUID
    table_id: UUID
    guest_count: int = Field(gt=0, le=100)
    start_at: AwareDatetime
    end_at: AwareDatetime
    items: list[MenuSelectionIn] = Field(min_length=1, max_length=50)


class AvailabilityQuery(BaseModel):
    start_at: AwareDatetime
    end_at: AwareDatetime
    guest_count: int = Field(gt=0, le=100)


class AvailabilityTableOut(BaseModel):
    id: UUID
    branch_id: UUID
    table_code: str
    capacity: int
    operational_status: str


class AvailabilityOut(BaseModel):
    branch_id: UUID
    start_at: datetime
    end_at: datetime
    guest_count: int
    tables: list[AvailabilityTableOut]


class BookingItemOut(BaseModel):
    menu_item_id: UUID
    menu_name: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class PaymentOut(BaseModel):
    id: UUID
    booking_id: UUID
    amount: Decimal
    attempt_number: int
    method: str
    status: str
    deadline_at: datetime
    paid_at: datetime | None
    transaction_reference: str | None


class BookingOut(BaseModel):
    id: UUID
    booking_code: str
    customer_id: UUID
    branch_id: UUID
    table_id: UUID
    guest_count: int
    start_at: datetime
    end_at: datetime
    status: str
    minimum_menu: int
    total_menu_quantity: int
    total_amount: Decimal
    items: list[BookingItemOut]
    payment: PaymentOut | None
    created_at: datetime


class PaymentSimulationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outcome: Literal["SUCCESS", "FAILED"]


class PaymentSimulationOut(PaymentOut):
    booking_status: str
