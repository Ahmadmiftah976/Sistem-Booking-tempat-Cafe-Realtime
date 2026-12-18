"""PostgreSQL-backed booking/payment and authorization API coverage."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select

from app.business_logic.security import create_session
from app.data_access.database import get_session
from app.data_access.models import (
    Booking,
    Branch,
    BranchMembership,
    CafeTable,
    MenuItem,
    Organization,
    Payment,
    RealtimeOutbox,
    User,
)
from app.main import app


def setup_booking_client(db_session):
    suffix = uuid4().hex
    owner = User(name="Booking Owner", email=f"owner-{suffix}@example.test", password_hash="test-hash")
    customer = User(name="Booking Customer", email=f"customer-{suffix}@example.test", password_hash="test-hash")
    other = User(name="Other Customer", email=f"other-{suffix}@example.test", password_hash="test-hash")
    organization = Organization(name=f"Booking Org {suffix}", owner=owner)
    branch = Branch(organization=organization, name="Central", address="Makassar", timezone="Asia/Makassar")
    branch_other = Branch(organization=organization, name="North", address="Makassar", timezone="Asia/Makassar")
    table = CafeTable(branch=branch, table_code="A01", capacity=4)
    table_other = CafeTable(branch=branch_other, table_code="B01", capacity=4)
    coffee = MenuItem(branch=branch, name="Coffee", price=Decimal("15000.00"), is_available=True)
    tea = MenuItem(branch=branch, name="Tea", price=Decimal("10000.00"), is_available=True)
    foreign_menu = MenuItem(branch=branch_other, name="Foreign", price=Decimal("5000.00"), is_available=True)
    db_session.add_all([owner, customer, other, organization, branch, branch_other, table, table_other, coffee, tea, foreign_menu])
    db_session.flush()
    token, _ = create_session(db_session, customer)
    other_token, _ = create_session(db_session, other)
    staff = User(name="Branch Staff", email=f"staff-{suffix}@example.test", password_hash="test-hash")
    db_session.add(staff)
    db_session.flush()
    staff_token, _ = create_session(db_session, staff)
    db_session.add(BranchMembership(user_id=staff.id, branch_id=branch.id, role="STAFF"))
    db_session.commit()

    def override_session():
        yield db_session

    app.dependency_overrides[get_session] = override_session
    return TestClient(app), {
        "customer": {"Authorization": f"Bearer {token}"},
        "other": {"Authorization": f"Bearer {other_token}"},
        "staff": {"Authorization": f"Bearer {staff_token}"},
        "branch": branch,
        "branch_other": branch_other,
        "table": table,
        "table_other": table_other,
        "coffee": coffee,
        "tea": tea,
        "foreign_menu": foreign_menu,
        "customer_user": customer,
    }


def booking_payload(data, *, start=None, end=None, table_id=None, guest_count=2, items=None):
    start = start or (datetime.now(timezone.utc) + timedelta(days=2)).replace(microsecond=0)
    end = end or (start + timedelta(hours=2))
    return {
        "branch_id": str(data["branch"].id),
        "table_id": str(table_id or data["table"].id),
        "guest_count": guest_count,
        "start_at": start.isoformat(),
        "end_at": end.isoformat(),
        "items": items if items is not None else [
            {"menu_item_id": str(data["coffee"].id), "quantity": 2}
        ],
    }


def test_booking_snapshots_prices_and_uses_total_quantity(db_session):
    client, data = setup_booking_client(db_session)
    try:
        payload = booking_payload(data, guest_count=4, items=[
            {"menu_item_id": str(data["coffee"].id), "quantity": 1},
            {"menu_item_id": str(data["coffee"].id), "quantity": 1},
        ])
        created = client.post("/api/v1/bookings", headers=data["customer"], json=payload)
        assert created.status_code == 201, created.text
        body = created.json()
        assert body["status"] == "PENDING_PAYMENT"
        assert body["minimum_menu"] == 2
        assert body["total_menu_quantity"] == 2
        assert body["total_amount"] == "30000.00"
        assert len(body["items"]) == 1
        assert body["payment"]["status"] == "PENDING"
        assert body["payment"]["amount"] == "30000.00"
        repeated_session = client.post(
            f"/api/v1/bookings/{body['id']}/payment-sessions", headers=data["customer"]
        )
        assert repeated_session.status_code == 200
        assert repeated_session.json()["id"] == body["payment"]["id"]

        data["coffee"].price = Decimal("99999.00")
        db_session.commit()
        detail = client.get(f"/api/v1/bookings/{body['id']}", headers=data["customer"]).json()
        assert detail["total_amount"] == "30000.00"
        assert detail["items"][0]["unit_price"] == "15000.00"
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_capacity_minimum_menu_time_and_branch_validation(db_session):
    client, data = setup_booking_client(db_session)
    try:
        too_many = client.post("/api/v1/bookings", headers=data["customer"], json=booking_payload(data, guest_count=5))
        assert too_many.status_code == 422
        zero_guest = booking_payload(data)
        zero_guest["guest_count"] = 0
        assert client.post("/api/v1/bookings", headers=data["customer"], json=zero_guest).status_code == 422
        insufficient = client.post("/api/v1/bookings", headers=data["customer"], json=booking_payload(data, items=[{"menu_item_id": str(data["coffee"].id), "quantity": 1}]))
        assert insufficient.status_code == 422
        mismatch = client.post("/api/v1/bookings", headers=data["customer"], json=booking_payload(data, items=[{"menu_item_id": str(data["foreign_menu"].id), "quantity": 2}]))
        assert mismatch.status_code == 422
        missing = client.post("/api/v1/bookings", headers=data["customer"], json=booking_payload(data, items=[{"menu_item_id": str(uuid4()), "quantity": 2}]))
        assert missing.status_code == 404
        invalid_range = booking_payload(data)
        invalid_range["end_at"] = invalid_range["start_at"]
        assert client.post("/api/v1/bookings", headers=data["customer"], json=invalid_range).status_code == 422
        naive = booking_payload(data)
        naive["start_at"] = naive["start_at"].replace("+00:00", "")
        assert client.post("/api/v1/bookings", headers=data["customer"], json=naive).status_code == 422
        data["tea"].is_available = False
        db_session.commit()
        unavailable = client.post("/api/v1/bookings", headers=data["customer"], json=booking_payload(data, items=[{"menu_item_id": str(data["tea"].id), "quantity": 2}]))
        assert unavailable.status_code == 422
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_pending_is_not_blocker_confirmation_conflict_and_availability(db_session):
    client, data = setup_booking_client(db_session)
    try:
        payload = booking_payload(data)
        first = client.post("/api/v1/bookings", headers=data["customer"], json=payload).json()
        second = client.post("/api/v1/bookings", headers=data["customer"], json=payload).json()
        availability_url = f"/api/v1/branches/{data['branch'].id}/availability"
        params = {"start_at": payload["start_at"], "end_at": payload["end_at"], "guest_count": 2}
        available = client.get(availability_url, params=params)
        assert available.status_code == 200
        assert [item["id"] for item in available.json()["tables"]] == [str(data["table"].id)]
        past_params = dict(params)
        past_start = datetime.now(timezone.utc) - timedelta(days=1)
        past_params["start_at"] = past_start.isoformat()
        past_params["end_at"] = (past_start + timedelta(hours=1)).isoformat()
        assert client.get(availability_url, params=past_params).status_code == 422

        first_payment = first["payment"]["id"]
        success = client.post(f"/api/v1/payments/{first_payment}/simulate", headers=data["customer"], json={"outcome": "SUCCESS"})
        assert success.status_code == 200
        assert success.json()["status"] == "SUCCESS"
        reference = success.json()["transaction_reference"]
        replay = client.post(f"/api/v1/payments/{first_payment}/simulate", headers=data["customer"], json={"outcome": "FAILED"})
        assert replay.status_code == 200
        assert replay.json()["status"] == "SUCCESS"
        assert replay.json()["transaction_reference"] == reference

        assert client.get(availability_url, params=params).json()["tables"] == []
        nonoverlap = dict(params)
        nonoverlap["start_at"] = (datetime.fromisoformat(params["end_at"]) + timedelta(hours=1)).isoformat()
        nonoverlap["end_at"] = (datetime.fromisoformat(nonoverlap["start_at"]) + timedelta(hours=1)).isoformat()
        assert len(client.get(availability_url, params=nonoverlap).json()["tables"]) == 1

        rejected = client.post(f"/api/v1/payments/{second['payment']['id']}/simulate", headers=data["customer"], json={"outcome": "SUCCESS"})
        assert rejected.status_code == 409
        assert rejected.json()["status"] == "REJECTED"
        second_booking = db_session.get(Booking, second["id"])
        assert second_booking.status == "REJECTED"
        assert db_session.query(Booking).filter(Booking.table_id == data["table"].id, Booking.status == "CONFIRMED").count() == 1
        assert db_session.query(RealtimeOutbox).filter(RealtimeOutbox.event_type == "BOOKING_CONFIRMED").count() == 1
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_failed_payment_retry_expiration_and_amount_tampering(db_session):
    client, data = setup_booking_client(db_session)
    try:
        created = client.post("/api/v1/bookings", headers=data["customer"], json=booking_payload(data)).json()
        first_id = created["payment"]["id"]
        tampered = client.post(f"/api/v1/payments/{first_id}/simulate", headers=data["customer"], json={"outcome": "SUCCESS", "amount": "0.01"})
        assert tampered.status_code == 422
        failed = client.post(f"/api/v1/payments/{first_id}/simulate", headers=data["customer"], json={"outcome": "FAILED"})
        assert failed.status_code == 200
        assert failed.json()["status"] == "FAILED"
        assert failed.json()["booking_status"] == "PENDING_PAYMENT"
        retry = client.post(f"/api/v1/bookings/{created['id']}/payment-sessions", headers=data["customer"])
        assert retry.status_code == 201
        second_id = retry.json()["id"]
        assert second_id != first_id
        assert retry.json()["attempt_number"] == 2

        payment = db_session.get(Payment, second_id)
        payment.deadline_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db_session.commit()
        expired = client.get(f"/api/v1/payments/{second_id}", headers=data["customer"])
        assert expired.status_code == 200
        assert expired.json()["status"] == "EXPIRED"
        assert db_session.get(Booking, created["id"]).status == "EXPIRED"
        assert client.post(f"/api/v1/payments/{first_id}/simulate", headers=data["other"], json={"outcome": "SUCCESS"}).status_code == 404
        assert client.get(f"/api/v1/bookings/{created['id']}", headers=data["other"]).status_code == 404
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_booking_branch_listing_isolation_and_operational_availability(db_session):
    client, data = setup_booking_client(db_session)
    try:
        payload = booking_payload(data)
        booking = client.post("/api/v1/bookings", headers=data["customer"], json=payload).json()
        assert client.get(f"/api/v1/branches/{data['branch'].id}/bookings", headers=data["customer"]).status_code == 403
        assert client.get(f"/api/v1/branches/{data['branch'].id}/bookings", headers=data["staff"]).status_code == 200
        assert client.get(f"/api/v1/branches/{data['branch_other'].id}/bookings", headers=data["staff"]).status_code == 403

        data["table"].operational_status = "CLEANING"
        db_session.commit()
        params = {"start_at": payload["start_at"], "end_at": payload["end_at"], "guest_count": 2}
        assert client.get(f"/api/v1/branches/{data['branch'].id}/availability", params=params).json()["tables"] == []
        assert len(client.get(f"/api/v1/branches/{data['branch_other'].id}/availability", params=params).json()["tables"]) == 1
        assert client.get(f"/api/v1/bookings/{booking['id']}", headers=data["other"]).status_code == 404
        assert client.get("/api/v1/me/bookings", headers=data["customer"]).json()[0]["id"] == booking["id"]
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_database_prevents_multiple_pending_payments_per_booking(db_session):
    client, data = setup_booking_client(db_session)
    try:
        booking = client.post(
            "/api/v1/bookings", headers=data["customer"], json=booking_payload(data)
        ).json()
        with pytest.raises(IntegrityError):
            with db_session.begin_nested():
                db_session.add(Payment(
                    booking_id=booking["id"],
                    amount=Decimal("30000.00"),
                    attempt_number=2,
                    method="SIMULATED",
                    status="PENDING",
                    deadline_at=datetime.now(timezone.utc) + timedelta(minutes=5),
                ))
                db_session.flush()

        with pytest.raises(IntegrityError):
            with db_session.begin_nested():
                db_session.add_all([
                    Payment(
                        booking_id=booking["id"],
                        amount=Decimal("30000.00"),
                        attempt_number=2,
                        method="SIMULATED",
                        status="FAILED",
                        deadline_at=datetime.now(timezone.utc) + timedelta(minutes=5),
                        transaction_reference="duplicate-reference",
                    ),
                    Payment(
                        booking_id=booking["id"],
                        amount=Decimal("30000.00"),
                        attempt_number=3,
                        method="SIMULATED",
                        status="FAILED",
                        deadline_at=datetime.now(timezone.utc) + timedelta(minutes=5),
                        transaction_reference="duplicate-reference",
                    ),
                ])
                db_session.flush()
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_database_exclusion_constraint_rejects_overlapping_confirmed_bookings(db_session):
    client, data = setup_booking_client(db_session)
    try:
        payload = booking_payload(data)
        first = client.post("/api/v1/bookings", headers=data["customer"], json=payload).json()
        second = client.post("/api/v1/bookings", headers=data["other"], json=payload).json()
        db_session.get(Booking, first["id"]).status = "CONFIRMED"
        db_session.flush()

        with pytest.raises(IntegrityError):
            with db_session.begin_nested():
                db_session.get(Booking, second["id"]).status = "CONFIRMED"
                db_session.flush()
    finally:
        app.dependency_overrides.pop(get_session, None)
