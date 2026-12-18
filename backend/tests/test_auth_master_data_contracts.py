"""Fast checks for credential handling and published auth/master-data contracts."""
import pytest
import base64
import hashlib
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.business_logic.security import hash_password, verify_password
from app.main import app
from app.presentation.schemas import RegisterIn


def test_password_hash_is_salted_and_verified() -> None:
    first = hash_password("a sufficiently long password")
    second = hash_password("a sufficiently long password")
    assert first != second
    assert verify_password("a sufficiently long password", first)
    assert not verify_password("incorrect password", first)
    assert not verify_password("anything", "malformed-hash")


def test_legacy_seed_password_hash_format_remains_verifiable() -> None:
    salt = b"legacy-seed-test-salt"
    password = b"legacy-random-secret"
    digest = hashlib.pbkdf2_hmac("sha256", password, salt, 600_000)
    encoded = "pbkdf2_sha256$600000$" + base64.urlsafe_b64encode(salt).decode() + "$" + base64.urlsafe_b64encode(digest).decode()
    assert verify_password(password.decode(), encoded)


def test_registration_rejects_short_password_and_invalid_email() -> None:
    with pytest.raises(ValidationError):
        RegisterIn(name="Test", email="not-an-email", password="short")


def test_protected_profile_rejects_missing_bearer_token() -> None:
    response = TestClient(app).get("/api/v1/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_master_data_routes_are_in_openapi_and_responses_exclude_credentials() -> None:
    schema = TestClient(app).get("/openapi.json").json()
    for path in (
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/organizations",
        "/api/v1/branches/{branch_id}/tables",
        "/api/v1/branches/{branch_id}/menus",
    ):
        assert path in schema["paths"]
    assert "password_hash" not in schema["components"]["schemas"]["UserOut"]["properties"]
    assert "owner_id" not in schema["components"]["schemas"]["OrganizationOut"]["properties"]
