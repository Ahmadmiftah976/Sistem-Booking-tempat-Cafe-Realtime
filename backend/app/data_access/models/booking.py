"""Booking, order snapshot, payment, and customer review models."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.data_access.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


BOOKING_STATUSES = "'PENDING_PAYMENT', 'CONFIRMED', 'CHECKED_IN', 'COMPLETED', 'EXPIRED', 'CANCELLED', 'REJECTED'"
PAYMENT_STATUSES = "'PENDING', 'SUCCESS', 'FAILED', 'EXPIRED', 'REJECTED'"


class Booking(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "bookings"
    __table_args__ = (
        UniqueConstraint("booking_code", name="booking_code"),
        CheckConstraint("guest_count > 0", name="positive_guest_count"),
        CheckConstraint("start_at < end_at", name="valid_time_range"),
        CheckConstraint(f"status IN ({BOOKING_STATUSES})", name="valid_status"),
        ExcludeConstraint(
            ("table_id", "="),
            (text("tstzrange(start_at, end_at, '[)')"), "&&"),
            where=text("status IN ('CONFIRMED', 'CHECKED_IN')"),
            using="gist",
            name="excl_bookings_table_time_no_overlap",
        ),
        ForeignKeyConstraint(
            ["table_id", "branch_id"],
            ["cafe_tables.id", "cafe_tables.branch_id"],
            name="fk_bookings_table_branch_cafe_tables",
        ),
        Index("ix_bookings_table_time_status", "table_id", "start_at", "end_at", "status"),
        Index("ix_bookings_branch_start", "branch_id", "start_at"),
    )

    booking_code: Mapped[str] = mapped_column(String(40), nullable=False)
    customer_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("branches.id"), nullable=False
    )
    table_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    guest_count: Mapped[int] = mapped_column(nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, server_default=text("'PENDING_PAYMENT'")
    )

    customer: Mapped["User"] = relationship(
        back_populates="bookings", foreign_keys=[customer_id]
    )
    branch: Mapped["Branch"] = relationship(back_populates="bookings", foreign_keys=[branch_id])
    table: Mapped["CafeTable"] = relationship(
        back_populates="bookings",
        primaryjoin="and_(CafeTable.id == Booking.table_id, CafeTable.branch_id == Booking.branch_id)",
        foreign_keys=[table_id],
    )
    items: Mapped[list["BookingItem"]] = relationship(back_populates="booking")
    payments: Mapped[list["Payment"]] = relationship(back_populates="booking")
    review: Mapped["CustomerReview | None"] = relationship(back_populates="booking", uselist=False)


class BookingItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "booking_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="positive_quantity"),
        CheckConstraint("unit_price >= 0", name="nonnegative_unit_price"),
    )

    booking_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    menu_item_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("menu_items.id"), nullable=False, index=True
    )
    quantity: Mapped[int] = mapped_column(nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    booking: Mapped[Booking] = relationship(back_populates="items")
    menu_item: Mapped["MenuItem"] = relationship(back_populates="booking_items")


class Payment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount >= 0", name="nonnegative_amount"),
        CheckConstraint(f"status IN ({PAYMENT_STATUSES})", name="valid_status"),
        UniqueConstraint("transaction_reference", name="payment_transaction_reference"),
        UniqueConstraint("booking_id", "attempt_number", name="payment_booking_attempt"),
        CheckConstraint("attempt_number > 0", name="positive_payment_attempt"),
        Index("ix_payments_status_deadline", "status", "deadline_at"),
        Index(
            "uq_payments_one_pending_per_booking",
            "booking_id",
            unique=True,
            postgresql_where=text("status = 'PENDING'"),
        ),
    )

    booking_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("bookings.id"), nullable=False, index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    attempt_number: Mapped[int] = mapped_column(nullable=False, server_default=text("1"))
    method: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'PENDING'")
    )
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    transaction_reference: Mapped[str | None] = mapped_column(String(100))

    booking: Mapped[Booking] = relationship(back_populates="payments")


class CustomerReview(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "customer_reviews"
    __table_args__ = (
        UniqueConstraint("booking_id", name="review_booking"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="rating_range"),
        CheckConstraint(
            "similarity_score IS NULL OR similarity_score BETWEEN 0.0 AND 1.0",
            name="similarity_score_range",
        ),
        CheckConstraint(
            "evaluation_grade IS NULL OR evaluation_grade IN ('A', 'B', 'C', 'D')",
            name="valid_evaluation_grade",
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    booking_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("bookings.id"), nullable=False
    )
    rating: Mapped[int] = mapped_column(nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    evaluation_grade: Mapped[str | None] = mapped_column(String(1))
    similarity_score: Mapped[float | None] = mapped_column(Float)
    notes: Mapped[str | None] = mapped_column(Text)

    user: Mapped["User"] = relationship(back_populates="reviews")
    booking: Mapped[Booking] = relationship(back_populates="review")
