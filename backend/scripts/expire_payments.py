"""Run one safe expiration batch; schedule repeated invocations externally."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.business_logic.booking_container import build_booking_services
from app.data_access.database import get_session_factory


def main() -> None:
    parser = argparse.ArgumentParser(description="Expire overdue CafeSeat payment sessions")
    parser.add_argument("--batch-size", type=int, default=100)
    args = parser.parse_args()
    session = get_session_factory()()
    try:
        processed = build_booking_services(session).expiration.process_due(args.batch_size)
    finally:
        session.close()
    print(f"Expired bookings processed: {processed}")


if __name__ == "__main__":
    main()
