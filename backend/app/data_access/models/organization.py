"""Organization and branch persistence models."""

from uuid import UUID

from sqlalchemy import Boolean, ForeignKey, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.data_access.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Organization(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "organizations"

    owner_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    branches: Mapped[list["Branch"]] = relationship(back_populates="organization")
    owner: Mapped["User"] = relationship(back_populates="owned_organizations")


class Branch(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "branches"
    organization_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    timezone: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    organization: Mapped[Organization] = relationship(back_populates="branches")
    memberships: Mapped[list["BranchMembership"]] = relationship(back_populates="branch")
    tables: Mapped[list["CafeTable"]] = relationship(back_populates="branch")
    menu_items: Mapped[list["MenuItem"]] = relationship(back_populates="branch")
    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="branch", foreign_keys="Booking.branch_id"
    )
    outbox_events: Mapped[list["RealtimeOutbox"]] = relationship(back_populates="branch")
