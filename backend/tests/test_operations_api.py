"""Authorization, transactional state transitions and report aggregation."""
from sqlalchemy import select
from pydantic import SecretStr

from app.business_logic.security import create_session
from app.config import Settings
from app.data_access.models import BranchMembership, RealtimeOutbox, User
from tests.test_booking_payment_api import booking_payload, setup_booking_client


def test_staff_booking_checkin_checkout_cleaning_and_outbox(db_session):
    client, data = setup_booking_client(db_session)
    try:
        pending = client.post("/api/v1/bookings", headers=data["customer"], json=booking_payload(data)).json()
        assert client.post(f"/api/v1/bookings/{pending['id']}/check-in", headers=data["staff"]).status_code == 409
        paid = client.post(f"/api/v1/payments/{pending['payment']['id']}/simulate", headers=data["customer"], json={"outcome": "SUCCESS"})
        assert paid.status_code == 200

        checked_in = client.post(f"/api/v1/bookings/{pending['id']}/check-in", headers=data["staff"])
        assert checked_in.status_code == 200 and checked_in.json()["status"] == "CHECKED_IN"
        assert client.post(f"/api/v1/bookings/{pending['id']}/check-in", headers=data["staff"]).status_code == 409
        assert client.post(f"/api/v1/bookings/{pending['id']}/check-out", headers=data["other"]).status_code == 403

        checked_out = client.post(f"/api/v1/bookings/{pending['id']}/check-out", headers=data["staff"])
        assert checked_out.status_code == 200 and checked_out.json()["status"] == "COMPLETED"
        assert data["table"].operational_status == "CLEANING"
        assert client.post(f"/api/v1/tables/{data['table'].id}/cleaning-complete", headers=data["staff"]).json()["operational_status"] == "ACTIVE"
        events = list(db_session.scalars(select(RealtimeOutbox).where(RealtimeOutbox.branch_id == data["branch"].id)))
        assert {event.event_type for event in events} >= {"BOOKING_CONFIRMED", "CUSTOMER_CHECKED_IN", "CUSTOMER_CHECKED_OUT", "TABLE_STATUS_CHANGED"}
    finally:
        client.close()


def test_branch_and_organization_reports_are_authorized_and_database_backed(db_session):
    client, data = setup_booking_client(db_session)
    try:
        pending = client.post("/api/v1/bookings", headers=data["customer"], json=booking_payload(data)).json()
        assert client.get(f"/api/v1/reports/branches/{data['branch'].id}", headers=data["staff"]).status_code == 403
        staff_permissions = client.get("/api/v1/me/permissions", headers=data["staff"])
        assert staff_permissions.status_code == 200
        assert staff_permissions.json()["branch_roles"] == {str(data["branch"].id): "STAFF"}
        assert client.get(f"/api/v1/reports/branches/{data['branch_other'].id}", headers=data["staff"]).status_code == 403
        assert client.get(f"/api/v1/reports/branches/{data['branch'].id}", headers=data["customer"]).status_code == 403
        assert client.get(f"/api/v1/reports/organizations/{data['branch'].organization.id}", headers=data["staff"]).status_code == 403

        admin = User(name="Branch Admin", email=f"admin-{data['branch'].id}@example.test", password_hash="test-hash")
        db_session.add(admin)
        db_session.flush()
        admin_token, _ = create_session(db_session, admin)
        db_session.add(BranchMembership(user_id=admin.id, branch_id=data["branch"].id, role="BRANCH_ADMIN"))
        db_session.commit()
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        assert client.get(f"/api/v1/reports/branches/{data['branch'].id}", headers=admin_headers).status_code == 200
        assert client.get(f"/api/v1/reports/branches/{data['branch_other'].id}", headers=admin_headers).status_code == 403

        data["coffee"].is_available = False
        db_session.commit()
        managed_menus = client.get(f"/api/v1/branches/{data['branch'].id}/menus/manage", headers=admin_headers)
        public_menus = client.get(f"/api/v1/branches/{data['branch'].id}/menus")
        assert managed_menus.status_code == 200
        assert any(item["id"] == str(data["coffee"].id) and not item["is_available"] for item in managed_menus.json())
        assert all(item["id"] != str(data["coffee"].id) for item in public_menus.json())

        owner = data["branch"].organization.owner
        token, _ = create_session(db_session, owner)
        owner_headers = {"Authorization": f"Bearer {token}"}
        owner_permissions = client.get("/api/v1/me/permissions", headers=owner_headers).json()
        assert str(data["branch"].organization.id) in owner_permissions["owned_organizations"]
        response = client.get(f"/api/v1/reports/organizations/{data['branch'].organization.id}", headers=owner_headers)
        assert response.status_code == 200
        body = response.json()
        assert body["booking_counts"]["PENDING_PAYMENT"] == 1
        assert {branch["branch_id"] for branch in body["branches"]} == {str(data["branch"].id), str(data["branch_other"].id)}
        assert body["payment_counts"]["PENDING"] == 1
        dated = client.get(f"/api/v1/reports/organizations/{data['branch'].organization.id}?local_date=2026-12-20", headers=owner_headers)
        assert dated.status_code == 200
        assert dated.json()["period"]["local_date"] == "2026-12-20"
        invalid_period = client.get(f"/api/v1/reports/branches/{data['branch'].id}?start_at=2026-12-20T12:00:00Z&end_at=2026-12-20T11:00:00Z", headers=admin_headers)
        assert invalid_period.status_code == 422
        assert pending["id"]
    finally:
        client.close()


def test_cleaning_does_not_activate_maintenance_table(db_session):
    client, data = setup_booking_client(db_session)
    try:
        data["table"].operational_status = "MAINTENANCE"
        db_session.commit()
        response = client.post(f"/api/v1/tables/{data['table'].id}/cleaning-complete", headers=data["staff"])
        assert response.status_code == 409
        assert data["table"].operational_status == "MAINTENANCE"
    finally:
        client.close()


def test_realtime_ticket_consumption_is_internal_one_use_and_branch_scoped(db_session, monkeypatch):
    client, data = setup_booking_client(db_session)
    secret = "test-only-realtime-consumer-secret-32-plus"
    monkeypatch.setattr("app.presentation.routes.realtime.get_settings", lambda: Settings(realtime_ticket_consumer_secret=SecretStr(secret)))
    try:
        issued = client.post("/api/v1/realtime/ticket", headers=data["staff"], json={"branch_id": str(data["branch"].id)})
        assert issued.status_code == 200
        ticket = issued.json()["ticket"]
        body = {"ticket": ticket, "branch_id": str(data["branch"].id)}
        assert client.post("/api/v1/realtime/ticket/consume", json=body).status_code == 401
        consumed = client.post("/api/v1/realtime/ticket/consume", headers={"X-Realtime-Consumer-Secret": secret}, json=body)
        assert consumed.status_code == 200 and consumed.json()["user_id"]
        assert "session_token" in consumed.json()
        assert client.post("/api/v1/realtime/ticket/consume", headers={"X-Realtime-Consumer-Secret": secret}, json=body).status_code == 401
    finally:
        client.close()
