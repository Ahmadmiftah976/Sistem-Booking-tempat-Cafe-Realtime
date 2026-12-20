"""Contracts for operational transitions and database reports."""
from datetime import date, datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class OperationBookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    booking_code: str
    status: str
    branch_id: UUID
    table_id: UUID


class ReportPeriodOut(BaseModel):
    start_at: datetime | None
    end_at: datetime | None
    local_date: date | None = None


class BranchReportOut(BaseModel):
    branch_id: UUID
    period: ReportPeriodOut
    booking_counts: dict[str, int]
    payment_counts: dict[str, int]
    table_snapshot: dict[str, int]
    metric_definitions: dict[str, str]


class OrganizationBranchReportOut(BaseModel):
    branch_id: UUID
    branch_name: str
    booking_counts: dict[str, int]
    payment_counts: dict[str, int]
    table_snapshot: dict[str, int]


class OrganizationReportOut(BaseModel):
    organization_id: UUID
    period: ReportPeriodOut
    booking_counts: dict[str, int]
    payment_counts: dict[str, int]
    table_snapshot: dict[str, int]
    branches: list[OrganizationBranchReportOut]
    metric_definitions: dict[str, str]
