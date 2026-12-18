"""Create the dedicated test database if missing; never drop any database."""

import sys
from pathlib import Path

from sqlalchemy import create_engine, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.data_access.database import get_database_url


def main() -> None:
    database_url = get_database_url()
    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
            exists = connection.execute(
                text("SELECT 1 FROM pg_database WHERE datname = 'cafeseat_test'")
            ).scalar_one_or_none()
            if exists is None:
                quoted_name = connection.dialect.identifier_preparer.quote("cafeseat_test")
                connection.exec_driver_sql(f"CREATE DATABASE {quoted_name}")
                print("Created dedicated database cafeseat_test")
            else:
                print("Dedicated database cafeseat_test already exists")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
