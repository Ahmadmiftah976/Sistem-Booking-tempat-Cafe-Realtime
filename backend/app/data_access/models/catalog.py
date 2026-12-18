"""Branch-specific table and menu catalog models."""

from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.data_access.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class CafeTable(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "cafe_tables"
    __table_args__ = (
        UniqueConstraint("branch_id", "table_code", name="table_branch_code"),
        UniqueConstraint("id", "branch_id", name="table_id_branch"),
        CheckConstraint("capacity > 0", name="positive_capacity"),
        CheckConstraint(
            "operational_status IN ('ACTIVE', 'CLEANING', 'MAINTENANCE')",
            name="valid_operational_status",
        ),
    )

    branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("branches.id"), nullable=False, index=True
    )
    table_code: Mapped[str] = mapped_column(String(50), nullable=False)
    capacity: Mapped[int] = mapped_column(nullable=False)
    operational_status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'ACTIVE'")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    branch: Mapped["Branch"] = relationship(back_populates="tables")
    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="table",
        primaryjoin="and_(CafeTable.id == Booking.table_id, CafeTable.branch_id == Booking.branch_id)",
        foreign_keys="Booking.table_id",
    )


class MenuItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "menu_items"
    __table_args__ = (
        CheckConstraint("price >= 0", name="nonnegative_price"),
        Index("ix_menu_items_branch_available", "branch_id", "is_available"),
    )

    branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("branches.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    is_available: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )

    branch: Mapped["Branch"] = relationship(back_populates="menu_items")
    booking_items: Mapped[list["BookingItem"]] = relationship(back_populates="menu_item")
