"""Environment-backed application settings."""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration shared by API components, with secrets kept out of logs."""

    app_env: str = "development"
    database_url: SecretStr | None = None
    database_test_url: SecretStr | None = None
    secret_token: SecretStr | None = None
    realtime_ticket_consumer_secret: SecretStr | None = None
    access_token_expire_minutes: int = 30
    payment_session_duration_minutes: int = Field(default=5, gt=0)
    payment_max_attempts: int | None = Field(default=None, gt=0)
    websocket_url: str = "ws://localhost:3001"
    redis_url: str | None = None
    redis_events_channel: str = "cafeseat:realtime:events"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache

def get_settings() -> Settings:
    """Return cached process settings; tests can clear this cache when needed."""
    return Settings()
