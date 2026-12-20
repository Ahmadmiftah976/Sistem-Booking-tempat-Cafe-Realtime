"""Health and local configuration verification."""

from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.data_access.database import get_session
from app.main import app


def test_health_endpoint_returns_expected_response(monkeypatch) -> None:
    monkeypatch.setenv("APP_ENV", "test")
    get_settings.cache_clear()
    try:
        response = TestClient(app).get("/health/live")
    finally:
        get_settings.cache_clear()

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "environment": "test"}


def test_health_endpoint_rejects_unsupported_method() -> None:
    response = TestClient(app).post("/health/live")

    assert response.status_code == 405


def test_swagger_documentation_is_available() -> None:
    client = TestClient(app)

    docs_response = client.get("/docs")
    schema_response = client.get("/openapi.json")

    assert docs_response.status_code == 200
    assert schema_response.status_code == 200
    assert "/health/live" in schema_response.json()["paths"]


def test_database_readiness_uses_database_session(db_session) -> None:
    def override_session():
        yield db_session

    app.dependency_overrides[get_session] = override_session
    try:
        response = TestClient(app).get("/health/ready")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ready"}


def test_settings_load_non_secret_value_from_dotenv(tmp_path, monkeypatch) -> None:
    (tmp_path / ".env").write_text("APP_ENV=loaded-from-dotenv\n", encoding="utf-8")
    monkeypatch.delenv("APP_ENV", raising=False)
    monkeypatch.chdir(tmp_path)

    settings = Settings()

    assert settings.app_env == "loaded-from-dotenv"


def test_database_url_is_redacted_from_settings_repr() -> None:
    marker = "unit-test-only-password-marker"
    settings = Settings(
        database_url=f"postgresql+psycopg://demo:{marker}@localhost/cafeseat_dev"
    )

    assert marker not in repr(settings)
