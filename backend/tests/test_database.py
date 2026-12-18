"""Integration coverage for the PostgreSQL schema and demo seed."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.data_access.models import (
    AuditLog,
    Booking,
    BookingItem,
    Branch,
    BranchMembership,
    CafeTable,
    CustomerReview,
    MenuItem,
    Organization,
    Payment,
    RealtimeOutbox,
    User,
)
from app.data_access.seed import seed_data


def add_branch_graph(session):
    owner = User(name="Test Owner", email=f"owner-{uuid4()}@example.test", password_hash="test-hash")
    organization = Organization(name="Integration Test Cafe", owner=owner)
    branch = Branch(
        organization=organization,
        name="Integration Test Branch",
        address="Test address",
        timezone="Asia/Makassar",
    )
    user = User(name="Test Customer", email=f"test-{uuid4()}@example.test", password_hash="test-hash")
    table = CafeTable(branch=branch, table_code=f"T-{uuid4().hex[:8]}", capacity=4)
    menu = MenuItem(branch=branch, name="Test Coffee", price=Decimal("25000.00"))
    session.add_all([owner, organization, branch, user, table, menu])
    session.flush()
    return organization, branch, user, table, menu


def test_database_connection_points_to_isolated_test_database(test_engine) -> None:
    with test_engine.connect() as connection:
        assert connection.execute(text("SELECT current_database()")).scalar_one() == "cafeseat_test"


def test_model_creation_and_relationships(db_session) -> None:
    _, branch, user, table, menu = add_branch_graph(db_session)
    start = datetime.now(timezone.utc) + timedelta(days=2)
    booking = Booking(
        booking_code=f"CS-TEST-{uuid4().hex[:10]}",
        customer_id=user.id,
        branch_id=branch.id,
        table_id=table.id,
        guest_count=2,
        start_at=start,
        end_at=start + timedelta(hours=2),
    )
    db_session.add(booking)
    db_session.flush()
    item = BookingItem(
        booking_id=booking.id,
        menu_item_id=menu.id,
        quantity=2,
        unit_price=menu.price,
    )
    payment = Payment(
        booking_id=booking.id,
        amount=Decimal("50000.00"),
        method="SIMULATED",
        deadline_at=start - timedelta(days=1),
    )
    review = CustomerReview(
        user_id=user.id,
        booking_id=booking.id,
        rating=5,
        comment="Good",
        evaluation_grade="A",
        similarity_score=0.95,
        notes="Simulated evaluation",
    )
    membership = BranchMembership(user_id=user.id, branch_id=branch.id, role="STAFF")
    audit = AuditLog(user_id=user.id, endpoint="/test", status_code=200, action="TEST")
    outbox = RealtimeOutbox(
        branch_id=branch.id,
        event_type="TABLE_AVAILABILITY_CHANGED",
        payload={"branch_id": str(branch.id)},
    )
    db_session.add_all([item, payment, review, membership, audit, outbox])
    db_session.flush()

    assert booking.table.table_code == table.table_code
    assert booking.branch.organization.name == "Integration Test Cafe"
    assert booking.items[0].unit_price == Decimal("25000.00")
    assert booking.payments[0].status == "PENDING"
    assert booking.review.rating == 5
    assert outbox.payload["branch_id"] == str(branch.id)


def test_foreign_key_relationship_rejects_missing_parent(db_session) -> None:
    invalid_branch = Branch(
        organization_id=uuid4(),
        name="Orphan Branch",
        address="Nowhere",
        timezone="Asia/Makassar",
    )
    db_session.add(invalid_branch)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_unique_constraints_reject_duplicate_email(db_session) -> None:
    email = f"unique-{uuid4()}@example.test"
    db_session.add(User(name="First", email=email, password_hash="test-hash"))
    db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(User(name="Second", email=email, password_hash="test-hash"))
            db_session.flush()


def test_check_constraints_reject_invalid_capacity(db_session) -> None:
    _, branch, _, _, _ = add_branch_graph(db_session)
    invalid_table = CafeTable(branch_id=branch.id, table_code="ZERO", capacity=0)
    db_session.add(invalid_table)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_crud_operations(db_session) -> None:
    owner = User(name="CRUD Owner", email=f"owner-{uuid4()}@example.test", password_hash="test-hash")
    organization = Organization(name="CRUD Before", owner=owner)
    db_session.add(owner)
    db_session.add(organization)
    db_session.flush()
    identifier = organization.id

    organization.name = "CRUD After"
    db_session.flush()
    assert db_session.get(Organization, identifier).name == "CRUD After"

    db_session.delete(organization)
    db_session.flush()
    assert db_session.get(Organization, identifier) is None


def test_booking_table_composite_foreign_key_preserves_branch_integrity(db_session) -> None:
    organization, branch_a, user, table, _ = add_branch_graph(db_session)
    branch_b = Branch(
        organization_id=organization.id,
        name="Different Branch",
        address="Other address",
        timezone="Asia/Makassar",
    )
    db_session.add(branch_b)
    db_session.flush()
    start = datetime.now(timezone.utc) + timedelta(days=3)
    invalid_booking = Booking(
        booking_code=f"CS-TEST-{uuid4().hex[:10]}",
        customer_id=user.id,
        branch_id=branch_b.id,
        table_id=table.id,
        guest_count=1,
        start_at=start,
        end_at=start + timedelta(hours=1),
    )
    db_session.add(invalid_booking)

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_seed_is_idempotent(db_session) -> None:
    first = seed_data(db_session)
    second = seed_data(db_session)

    assert first == second
    assert first == {
        "organizations": 2,
        "branches": 3,
        "users": 5,
        "branch_memberships": 5,
        "cafe_tables": 9,
        "menu_items": 9,
    }
    assert db_session.scalar(select(Organization).where(Organization.name == "Kopi Sagara Group"))
