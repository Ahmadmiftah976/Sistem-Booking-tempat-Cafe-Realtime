"""Synchronous SQLAlchemy engine and request-scoped sessions."""

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


def get_database_url(*, for_tests: bool = False) -> str:
    """Read a database URL without ever including it in an error message."""
    settings = get_settings()
    configured = settings.database_test_url if for_tests else settings.database_url
    if for_tests and configured is None and settings.database_url is not None:
        development_url = make_url(settings.database_url.get_secret_value())
        if development_url.database != "cafeseat_dev":
            raise RuntimeError(
                "Set DATABASE_TEST_URL to the dedicated cafeseat_test database"
            )
        configured_url = development_url.set(database="cafeseat_test")
        configured_value = configured_url.render_as_string(hide_password=False)
    else:
        configured_value = configured.get_secret_value() if configured is not None else None
    if configured is None:
        if for_tests and configured_value is not None:
            return configured_value
        variable = "DATABASE_TEST_URL" if for_tests else "DATABASE_URL"
        raise RuntimeError(f"{variable} must be configured in the environment")
    if for_tests and make_url(configured_value).database != "cafeseat_test":
        raise RuntimeError("Database tests are restricted to the cafeseat_test database")
    return configured_value


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create one process-wide synchronous engine using the psycopg driver."""
    return create_engine(get_database_url(), pool_pre_ping=True)


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_session() -> Generator[Session, None, None]:
    """Yield a session and always close it when the request finishes."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
