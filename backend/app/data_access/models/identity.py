"""User accounts and branch-scoped memberships."""

from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.data_access.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    memberships: Mapped[list["BranchMembership"]] = relationship(back_populates="user")
    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="customer", foreign_keys="Booking.customer_id"
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="user")
    reviews: Mapped[list["CustomerReview"]] = relationship(back_populates="user")


class BranchMembership(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "branch_memberships"
    __table_args__ = (
        UniqueConstraint("user_id", "branch_id", name="membership_user_branch"),
        CheckConstraint(
            "role IN ('CUSTOMER', 'STAFF', 'BRANCH_ADMIN', 'OWNER')", name="valid_role"
        ),
    )

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("branches.id"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(30), nullable=False)

    user: Mapped[User] = relationship(back_populates="memberships")
    branch: Mapped["Branch"] = relationship(back_populates="memberships")
