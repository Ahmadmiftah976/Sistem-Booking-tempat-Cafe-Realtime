"""PostgreSQL-only integration fixtures isolated from development data."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.data_access.database import get_database_url
from app.data_access.models import Base


@pytest.fixture(scope="session")
def test_engine():
    url = make_url(get_database_url(for_tests=True))
    if url.database != "cafeseat_test":
        pytest.fail("Database tests are permitted only against cafeseat_test")

    engine = create_engine(url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            current_database = connection.execute(text("SELECT current_database()")).scalar_one()
            if current_database != "cafeseat_test":
                pytest.fail("Refusing to run integration tests outside cafeseat_test")
        Base.metadata.drop_all(engine)
        with engine.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS alembic_version"))
        alembic_config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
        with engine.connect() as connection:
            alembic_config.attributes["connection"] = connection
            command.upgrade(alembic_config, "head")
        yield engine
    finally:
        Base.metadata.drop_all(engine)
        with engine.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS alembic_version"))
        engine.dispose()


@pytest.fixture
def db_session(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
