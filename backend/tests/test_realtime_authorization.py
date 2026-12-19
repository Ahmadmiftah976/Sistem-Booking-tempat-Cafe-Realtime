"""Realtime authorization delegates identity/session checks to CafeSeat auth."""
from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from app.business_logic.security import create_session
from app.data_access.database import get_session
from app.data_access.models import Branch, BranchMembership, Organization, User
from app.main import app


def test_realtime_session_and_branch_scope_use_existing_auth(db_session):
    suffix = uuid4().hex
    owner = User(name="Realtime Owner", email=f"owner-{suffix}@example.test", password_hash="test")
    staff = User(name="Realtime Staff", email=f"staff-{suffix}@example.test", password_hash="test")
    customer = User(name="Realtime Customer", email=f"customer-{suffix}@example.test", password_hash="test")
    org = Organization(name=f"Realtime Org {suffix}", owner=owner)
    branch_a = Branch(organization=org, name="Realtime A", address="Makassar", timezone="UTC")
    branch_b = Branch(organization=org, name="Realtime B", address="Makassar", timezone="UTC")
    db_session.add_all([owner, staff, customer, org, branch_a, branch_b])
    db_session.flush()
    owner_token, _ = create_session(db_session, owner)
    staff_token, staff_auth_session = create_session(db_session, staff)
    customer_token, _ = create_session(db_session, customer)
    staff_membership = BranchMembership(user_id=staff.id, branch_id=branch_a.id, role="STAFF")
    db_session.add(staff_membership)
    db_session.commit()

    def override_session():
        yield db_session

    app.dependency_overrides[get_session] = override_session
    client = TestClient(app)
    try:
        owner_headers = {"Authorization": f"Bearer {owner_token}"}
        staff_headers = {"Authorization": f"Bearer {staff_token}"}
        customer_headers = {"Authorization": f"Bearer {customer_token}"}
        session = client.get("/api/v1/realtime/session", headers=owner_headers)
        assert session.status_code == 200
        assert session.json() == {"user_id": str(owner.id)}
        assert owner_token not in session.text

        owner_a = client.post("/api/v1/realtime/authorize-branch", headers=owner_headers, json={"branch_id": str(branch_a.id)})
        staff_a = client.post("/api/v1/realtime/authorize-branch", headers=staff_headers, json={"branch_id": str(branch_a.id)})
        staff_b = client.post("/api/v1/realtime/authorize-branch", headers=staff_headers, json={"branch_id": str(branch_b.id)})
        customer_b = client.post("/api/v1/realtime/authorize-branch", headers=customer_headers, json={"branch_id": str(branch_b.id)})
        assert owner_a.json()["access_scope"] == "OWNER"
        assert staff_a.json()["access_scope"] == "STAFF"
        assert staff_b.json()["access_scope"] == "PUBLIC"
        assert customer_b.json()["access_scope"] == "PUBLIC"

        staff_auth_session.revoked_at = datetime.now(timezone.utc)
        db_session.commit()
        assert client.get("/api/v1/realtime/session", headers=staff_headers).status_code == 401
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_realtime_authorization_rejects_unknown_or_inactive_branch(db_session):
    owner = User(name="Inactive Owner", email=f"inactive-{uuid4().hex}@example.test", password_hash="test")
    organization = Organization(name=f"Inactive Org {uuid4().hex}", owner=owner)
    branch = Branch(organization=organization, name="Inactive", address="Makassar", timezone="UTC", is_active=False)
    db_session.add_all([owner, organization, branch])
    db_session.flush()
    token, _ = create_session(db_session, owner)
    db_session.commit()

    def override_session():
        yield db_session

    app.dependency_overrides[get_session] = override_session
    try:
        response = TestClient(app).post(
            "/api/v1/realtime/authorize-branch",
            headers={"Authorization": f"Bearer {token}"},
            json={"branch_id": str(branch.id)},
        )
        assert response.status_code == 404
    finally:
        app.dependency_overrides.pop(get_session, None)
