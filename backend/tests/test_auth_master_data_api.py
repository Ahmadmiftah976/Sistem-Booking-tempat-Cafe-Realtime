"""Database-backed auth, role-scope and master-data API coverage."""
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.data_access.database import get_session
from app.data_access.models import AuthSession, User
from app.main import app
from app.business_logic.provisioning import provision_first_owner
from app.business_logic.security import token_digest, verify_password


def client_for(db_session):
    def override_session():
        yield db_session

    app.dependency_overrides[get_session] = override_session
    return TestClient(app)


def register(client: TestClient, email: str, name: str = "CafeSeat User") -> tuple[str, dict]:
    response = client.post("/api/v1/auth/register", json={"name": name, "email": email, "password": "Correct-Horse-123"})
    assert response.status_code == 201, response.text
    data = response.json()
    assert "password_hash" not in data["user"]
    assert "password" not in data["user"]
    return data["access_token"], data["user"]


def provision_owner(client: TestClient, db_session, email: str, name: str) -> tuple[str, dict]:
    password = "Provisioned-Owner-123"
    provision_first_owner(db_session, name=name, email=email, password=password, organization_name=f"{name} Existing Organization")
    db_session.commit()
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    result = response.json()
    return result["access_token"], result["user"]


def test_registration_login_logout_profile_and_duplicate_email(db_session):
    client = client_for(db_session)
    try:
        token, user = register(client, "auth@example.test", "Original Name")
        stored_user = db_session.scalar(select(User).where(User.id == user["id"]))
        assert stored_user.password_hash != "Correct-Horse-123"
        assert verify_password("Correct-Horse-123", stored_user.password_hash)
        stored_session = db_session.scalar(select(AuthSession).where(AuthSession.token_digest == token_digest(token)))
        assert stored_session is not None and stored_session.token_digest != token
        assert len(stored_session.token_digest) == 64
        attempted_escalation = client.post("/api/v1/auth/register", json={"name": "Escalation", "email": "escalation@example.test", "password": "Correct-Horse-123", "role": "OWNER"})
        assert attempted_escalation.status_code == 201
        assert "role" not in attempted_escalation.json()["user"]
        assert client.post("/api/v1/organizations", headers={"Authorization": f"Bearer {attempted_escalation.json()['access_token']}"}, json={"name": "Unauthorized Org"}).status_code == 403
        assert client.post("/api/v1/auth/register", json={"name": "Duplicate", "email": "AUTH@example.test", "password": "Correct-Horse-123"}).status_code == 409
        assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"}).json()["id"] == user["id"]
        assert client.patch("/api/v1/me", headers={"Authorization": f"Bearer {token}"}, json={"name": "Updated Name"}).json()["name"] == "Updated Name"
        login = client.post("/api/v1/auth/login", json={"email": "AUTH@example.test", "password": "Correct-Horse-123"})
        assert login.status_code == 200
        expired_token = login.json()["access_token"]
        expired_session = db_session.scalar(select(AuthSession).where(AuthSession.token_digest == token_digest(expired_token)))
        expired_session.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db_session.commit()
        assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {expired_token}"}).status_code == 401
        assert client.post("/api/v1/auth/login", json={"email": "auth@example.test", "password": "wrong password"}).status_code == 401
        assert client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"}).status_code == 204
        assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    finally:
        app.dependency_overrides.pop(get_session, None)


def test_owner_scope_memberships_and_branch_catalog_crud(db_session):
    client = client_for(db_session)
    try:
        owner_token, _ = provision_owner(client, db_session, "owner-api@example.test", "Owner")
        other_token, _ = provision_owner(client, db_session, "other-api@example.test", "Other Owner")
        admin_token, admin = register(client, "admin-api@example.test", "Branch Admin")
        owner_headers = {"Authorization": f"Bearer {owner_token}"}
        other_headers = {"Authorization": f"Bearer {other_token}"}
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        org_response = client.post("/api/v1/organizations", headers=owner_headers, json={"name": "API Organization"})
        assert org_response.status_code == 201
        org = org_response.json()
        assert "owner_id" not in org
        org_id = org["id"]
        assert client.patch(f"/api/v1/organizations/{org_id}", headers=owner_headers, json={"name": "API Organization Updated"}).status_code == 200
        branch_response = client.post("/api/v1/branches", headers=owner_headers, params={"organization_id": org_id}, json={"name": "Downtown", "address": "Makassar", "timezone": "Asia/Makassar"})
        assert branch_response.status_code == 201
        branch_id = branch_response.json()["id"]
        other_org = client.post("/api/v1/organizations", headers=other_headers, json={"name": "Other Organization"}).json()
        other_branch = client.post("/api/v1/branches", headers=other_headers, params={"organization_id": other_org["id"]}, json={"name": "Other Branch", "address": "Elsewhere", "timezone": "UTC"}).json()

        assert client.patch(f"/api/v1/organizations/{org_id}", headers=other_headers, json={"name": "Hijack"}).status_code == 403
        assert client.put(f"/api/v1/branches/{branch_id}", headers=other_headers, json={"name": "Hijack", "address": "X", "timezone": "UTC"}).status_code == 403

        membership = client.put(f"/api/v1/branches/{branch_id}/memberships", headers=owner_headers, json={"user_id": admin["id"], "role": "BRANCH_ADMIN"})
        assert membership.status_code == 201
        assert client.get(f"/api/v1/branches/{branch_id}/memberships", headers=owner_headers).status_code == 200
        assert client.put(f"/api/v1/branches/{branch_id}/memberships", headers=owner_headers, json={"user_id": admin["id"], "role": "OWNER"}).status_code == 422
        assert client.post(f"/api/v1/branches/{other_branch['id']}/tables", headers=admin_headers, json={"table_code": "FOREIGN", "capacity": 2}).status_code == 403
        assert client.put(f"/api/v1/branches/{other_branch['id']}/memberships", headers=owner_headers, json={"user_id": admin["id"], "role": "STAFF"}).status_code == 403

        other_table = client.post(f"/api/v1/branches/{other_branch['id']}/tables", headers=other_headers, json={"table_code": "OTHER-1", "capacity": 2})
        assert other_table.status_code == 201
        assert client.put(f"/api/v1/tables/{other_table.json()['id']}", headers=admin_headers, json={"capacity": 6}).status_code == 403
        assert client.post(f"/api/v1/branches/{other_branch['id']}/menus", headers=admin_headers, json={"name": "Foreign menu", "price": "100.00"}).status_code == 403

        table_response = client.post(f"/api/v1/branches/{branch_id}/tables", headers=admin_headers, json={"table_code": "T-1", "capacity": 4, "operational_status": "ACTIVE"})
        assert table_response.status_code == 201
        table_id = table_response.json()["id"]
        assert client.post(f"/api/v1/branches/{branch_id}/tables", headers=admin_headers, json={"table_code": "T-1", "capacity": 2}).status_code == 409
        assert client.put(f"/api/v1/tables/{table_id}", headers=admin_headers, json={"capacity": 0}).status_code == 422
        assert client.patch(f"/api/v1/tables/{table_id}/operational-status", headers=admin_headers, params={"status": "CLEANING"}).status_code == 200
        assert client.delete(f"/api/v1/tables/{table_id}", headers=admin_headers).status_code == 204
        assert client.get(f"/api/v1/tables/{table_id}").status_code == 404

        menu_response = client.post(f"/api/v1/branches/{branch_id}/menus", headers=admin_headers, json={"name": "Coffee", "description": "Hot", "price": "25000.00", "is_available": True})
        assert menu_response.status_code == 201
        menu_id = menu_response.json()["id"]
        assert client.put(f"/api/v1/menus/{menu_id}", headers=admin_headers, json={"price": "27000.00"}).json()["price"] == "27000.00"
        assert client.put(f"/api/v1/menus/{menu_id}", headers=owner_headers, json={"price": "-1.00"}).status_code == 422
        assert client.delete(f"/api/v1/menus/{menu_id}", headers=admin_headers).status_code == 204
        assert client.get(f"/api/v1/menus/{menu_id}").status_code == 404

        staff_token, staff = register(client, "staff-api@example.test", "Staff")
        assert client.put(f"/api/v1/branches/{branch_id}/memberships", headers=owner_headers, json={"user_id": staff["id"], "role": "STAFF"}).status_code == 201
        assert client.post(f"/api/v1/branches/{branch_id}/tables", headers={"Authorization": f"Bearer {staff_token}"}, json={"table_code": "STAFF", "capacity": 2}).status_code == 403
        assert client.delete(f"/api/v1/branches/{branch_id}/memberships/{staff['id']}", headers=owner_headers).status_code == 204

        customer_token, _ = register(client, "customer-api@example.test")
        customer_headers = {"Authorization": f"Bearer {customer_token}"}
        assert client.post(f"/api/v1/branches/{branch_id}/tables", headers=customer_headers, json={"table_code": "X", "capacity": 2}).status_code == 403
        assert client.delete(f"/api/v1/branches/{branch_id}", headers=owner_headers).status_code == 204
        assert client.get(f"/api/v1/branches/{branch_id}").status_code == 404
        assert client.delete(f"/api/v1/organizations/{org_id}", headers=owner_headers).status_code == 204
    finally:
        app.dependency_overrides.pop(get_session, None)
