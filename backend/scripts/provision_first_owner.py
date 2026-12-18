"""Interactively provision a first organization owner on local cafeseat_dev only."""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.business_logic.provisioning import provision_first_owner
from app.config import get_settings
from app.data_access.database import get_engine, get_database_url
from sqlalchemy.engine import make_url


def main() -> None:
    settings = get_settings()
    if settings.app_env.lower() not in {"development", "demo"} or make_url(get_database_url()).database != "cafeseat_dev":
        raise SystemExit("Owner bootstrap is restricted to development/demo environment and cafeseat_dev")
    name = input("Owner name: ").strip()
    email = input("Owner email: ").strip().lower()
    organization_name = input("Organization name: ").strip()
    password = getpass.getpass("Owner password (minimum 10 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if not name or not organization_name or len(password) < 10 or password != confirmation:
        raise SystemExit("Invalid input; name/organization are required and passwords must match (10+ characters)")

    engine = get_engine()
    try:
        with Session(engine) as db, db.begin():
            if db.execute(text("SELECT current_database()")).scalar_one() != "cafeseat_dev":
                raise SystemExit("Refusing to provision outside cafeseat_dev")
            provision_first_owner(db, name=name, email=email, password=password, organization_name=organization_name)
        print("Owner and organization provisioned. The password was not displayed or logged.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
