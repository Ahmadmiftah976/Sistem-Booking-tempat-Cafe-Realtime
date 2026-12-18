"""Idempotent local demo data seeder; demo accounts are not login-enabled."""

import hashlib
import secrets
from base64 import urlsafe_b64encode
from decimal import Decimal
from uuid import UUID, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data_access.database import get_engine
from app.data_access.models import (
    Base,
    Branch,
    BranchMembership,
    CafeTable,
    MenuItem,
    Organization,
    User,
)

SEED_NAMESPACE = UUID("74e8c3a1-42ca-5dd6-b840-5d521a8d74e8")


def _seed_id(kind: str, key: str) -> UUID:
    return uuid5(SEED_NAMESPACE, f"{kind}:{key}")


def _new_disabled_password_hash() -> str:
    """Store a valid one-way hash for an unknown random secret, not a demo password."""
    salt = secrets.token_bytes(16)
    unknown_secret = secrets.token_bytes(32)
    digest = hashlib.pbkdf2_hmac("sha256", unknown_secret, salt, 600_000)
    return "pbkdf2_sha256$600000$" + urlsafe_b64encode(salt).decode() + "$" + urlsafe_b64encode(digest).decode()


def _by_id_or_add(session: Session, model: type, key: str, **values):
    identifier = _seed_id(model.__tablename__, key)
    instance = session.get(model, identifier)
    if instance is None:
        instance = model(id=identifier, **values)
        session.add(instance)
        session.flush()
    return instance


def seed_data(session: Session) -> dict[str, int]:
    """Insert the documented-scale demo catalog without duplicating stable IDs."""
    organizations = [
        _by_id_or_add(session, Organization, "sagara", name="Kopi Sagara Group"),
        _by_id_or_add(session, Organization, "ruang-senja", name="Ruang Senja Coffee"),
    ]

    branch_specs = [
        ("panakkukang", organizations[0], "Panakkukang", "Makassar", "Asia/Makassar"),
        ("losari", organizations[0], "Losari", "Makassar", "Asia/Makassar"),
        ("rappocini", organizations[1], "Rappocini", "Makassar", "Asia/Makassar"),
    ]
    branches = {
        key: _by_id_or_add(
            session,
            Branch,
            key,
            organization_id=organization.id,
            name=name,
            address=f"{address} - lokasi demo",
            timezone=timezone,
            is_active=True,
        )
        for key, organization, name, address, timezone in branch_specs
    }

    user_specs = [
        ("owner-sagara", "owner.sagara@example.test", "Demo Owner Sagara"),
        ("owner-senja", "owner.senja@example.test", "Demo Owner Senja"),
        ("admin-panakkukang", "admin.panakkukang@example.test", "Demo Admin Panakkukang"),
        ("staff-losari", "staff.losari@example.test", "Demo Staff Losari"),
        ("customer", "customer@example.test", "Demo Customer"),
    ]
    users: dict[str, User] = {}
    for key, email, name in user_specs:
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            user = _by_id_or_add(
                session,
                User,
                key,
                name=name,
                email=email,
                password_hash=_new_disabled_password_hash(),
            )
        users[key] = user

    membership_specs = [
        ("owner-sagara", "panakkukang", "OWNER"),
        ("owner-sagara", "losari", "OWNER"),
        ("owner-senja", "rappocini", "OWNER"),
        ("admin-panakkukang", "panakkukang", "BRANCH_ADMIN"),
        ("staff-losari", "losari", "STAFF"),
    ]
    for user_key, branch_key, role in membership_specs:
        key = f"{user_key}:{branch_key}"
        _by_id_or_add(
            session,
            BranchMembership,
            key,
            user_id=users[user_key].id,
            branch_id=branches[branch_key].id,
            role=role,
        )

    table_specs = [("T-01", 2), ("T-02", 4), ("T-03", 6)]
    for branch_key, branch in branches.items():
        for table_code, capacity in table_specs:
            _by_id_or_add(
                session,
                CafeTable,
                f"{branch_key}:{table_code}",
                branch_id=branch.id,
                table_code=table_code,
                capacity=capacity,
                operational_status="ACTIVE",
            )
        for name, description, price in [
            ("Kopi Susu", "Kopi susu demo", "28000.00"),
            ("Americano", "Kopi hitam demo", "24000.00"),
            ("Roti Bakar", "Roti bakar demo", "22000.00"),
        ]:
            _by_id_or_add(
                session,
                MenuItem,
                f"{branch_key}:{name}",
                branch_id=branch.id,
                name=name,
                description=description,
                price=Decimal(price),
                is_available=True,
            )

    return {
        "organizations": session.query(Organization).count(),
        "branches": session.query(Branch).count(),
        "users": session.query(User).count(),
        "branch_memberships": session.query(BranchMembership).count(),
        "cafe_tables": session.query(CafeTable).count(),
        "menu_items": session.query(MenuItem).count(),
    }


def main() -> None:
    from sqlalchemy.orm import Session

    engine = get_engine()
    try:
        with Session(engine) as session, session.begin():
            counts = seed_data(session)
        print("Seed complete: " + ", ".join(f"{name}={count}" for name, count in counts.items()))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
