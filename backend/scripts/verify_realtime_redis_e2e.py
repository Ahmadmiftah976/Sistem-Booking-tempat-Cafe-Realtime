"""Safe, namespaced booking/outbox fixture for the opt-in real Redis E2E test.

Only the dedicated cafeseat_test database is accepted. This utility never drops
rows, tables, or Redis keys; it creates uniquely named booking test records.
"""
import argparse
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import sys
import time
import traceback
from uuid import UUID, uuid4
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import get_settings

bootstrap_settings = get_settings()
test_database_url = bootstrap_settings.database_test_url
if test_database_url is None and bootstrap_settings.database_url is not None:
    development_url = make_url(bootstrap_settings.database_url.get_secret_value())
    if development_url.database == "cafeseat_dev":
        test_database_url = type(bootstrap_settings.database_url)(
            development_url.set(database="cafeseat_test").render_as_string(hide_password=False)
        )
if test_database_url is None:
    raise RuntimeError("DATABASE_TEST_URL or DATABASE_URL targeting cafeseat_dev is required")
test_database_url_value = test_database_url.get_secret_value()
os.environ["DATABASE_URL"] = test_database_url_value
os.environ["DATABASE_TEST_URL"] = test_database_url_value
get_settings.cache_clear()

from alembic import command
from alembic.config import Config
from redis import Redis
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.business_logic.booking_container import build_booking_services
from app.business_logic.expiration import ExpirationService
from app.business_logic.outbox_publisher import OutboxPublisher
from app.business_logic.payments import PaymentService
from app.data_access.database import get_database_url
from app.data_access.models import (
    Booking,
    Branch,
    CafeTable,
    MenuItem,
    Organization,
    Payment,
    RealtimeOutbox,
    User,
)
from app.data_access.repositories.booking_repository import SqlAlchemyBookingRepository
from app.data_access.repositories.outbox_repository import SqlAlchemyOutboxRepository
from app.presentation.booking_schemas import BookingCreateIn
from fastapi.testclient import TestClient
from app.main import app
from sqlalchemy import create_engine


def test_engine():
    url = make_url(get_database_url(for_tests=True))
    if url.database != "cafeseat_test":
        raise RuntimeError("real Redis integration is restricted to cafeseat_test")
    engine = create_engine(url, pool_pre_ping=True)
    with engine.connect() as connection:
        name = connection.execute(text("SELECT current_database()")).scalar_one()
        if name != "cafeseat_test":
            raise RuntimeError("refusing database outside cafeseat_test")
        config = Config(str(ROOT / "backend" / "alembic.ini"))
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        connection.commit()
    return engine


def prepare(engine, branch_id: UUID | None, *, start_offset_days: int):
    suffix = uuid4().hex
    with Session(engine) as session:
        pending_count = session.scalar(
            select(func.count(RealtimeOutbox.id)).where(RealtimeOutbox.published_at.is_(None))
        )
        if pending_count:
            raise RuntimeError("cafeseat_test has pending outbox rows; refusing to publish unrelated test data")

        if branch_id is None:
            owner = User(name="Redis E2E Owner", email=f"redis-owner-{suffix}@example.test", password_hash="test-only")
            customer = User(name="Redis E2E Customer", email=f"redis-customer-{suffix}@example.test", password_hash="test-only")
            organization = Organization(name=f"Redis E2E Org {suffix}", owner=owner)
            branch = Branch(organization=organization, name="Redis E2E Branch", address="Test", timezone="UTC")
            session.add_all([owner, customer, organization, branch])
            session.flush()
        else:
            branch = session.get(Branch, branch_id)
            if branch is None or not branch.is_active:
                raise RuntimeError("requested test branch does not exist or is inactive")
            customer = User(name="Redis E2E Customer", email=f"redis-customer-{suffix}@example.test", password_hash="test-only")
            session.add(customer)
            session.flush()

        table = CafeTable(branch_id=branch.id, table_code=f"E2E-{suffix[:12]}", capacity=4)
        menu = MenuItem(branch_id=branch.id, name=f"E2E menu {suffix[:8]}", price=Decimal("1.00"), is_available=True)
        session.add_all([table, menu])
        session.commit()

        start_at = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=2 + start_offset_days)
        payload = BookingCreateIn(
            branch_id=branch.id,
            table_id=table.id,
            guest_count=2,
            start_at=start_at,
            end_at=start_at + timedelta(hours=1),
            items=[{"menu_item_id": menu.id, "quantity": 2}],
        )
        services = build_booking_services(session)
        booking_result = services.bookings.create(customer.id, payload)
        return {
            "branch_id": str(branch.id),
            "booking_id": str(booking_result["id"]),
            "payment_id": str(booking_result["payment"]["id"]),
            "customer_id": str(customer.id),
            "booking_status": booking_result["status"],
        }


class FailingCommitRepository(SqlAlchemyBookingRepository):
    def commit(self) -> None:
        raise RuntimeError("intentional test transaction rollback")


def publish_booking(engine, booking_id: UUID, channel: str):
    settings = get_settings()
    with Session(engine) as session:
        booking = session.get(Booking, booking_id)
        if booking is None:
            raise RuntimeError("test booking not found")
        payment = session.scalar(
            select(Payment).where(Payment.booking_id == booking.id).order_by(Payment.attempt_number.desc())
        )
        if payment is None:
            raise RuntimeError("test payment not found")
        branch_id = booking.branch_id
        customer_id = booking.customer_id
        payment_id = payment.id
        existing_event_count = session.scalar(
            select(func.count(RealtimeOutbox.id)).where(RealtimeOutbox.branch_id == branch_id)
        )

        failed_repository = FailingCommitRepository(session)
        failed_service = PaymentService(failed_repository, ExpirationService(failed_repository))
        try:
            failed_service.simulate(payment_id, customer_id, "SUCCESS")
        except RuntimeError:
            pass
        else:
            raise RuntimeError("injected booking transaction failure did not occur")

    with Session(engine) as session:
        event_count = session.scalar(
            select(func.count(RealtimeOutbox.id)).where(RealtimeOutbox.branch_id == branch_id)
        )
        if event_count != existing_event_count:
            raise RuntimeError("rolled-back booking transaction left an outbox event")
    with Session(engine) as session:
        redis_client = Redis.from_url("redis://127.0.0.1:1/0", socket_connect_timeout=0.2, socket_timeout=0.2)
        failed = OutboxPublisher(
            session, SqlAlchemyOutboxRepository(session), redis_client, channel=channel
        ).publish_batch()
        redis_client.close()
        if failed.candidates != 0:
            raise RuntimeError("rolled-back event became visible to publisher")

    # The actual successful payment service transaction commits booking/payment/outbox.
    with Session(engine) as session:
        services = build_booking_services(session, settings)
        result = services.payments.simulate(payment_id, customer_id, "SUCCESS")
        if result["status"] != "SUCCESS" or result["booking_status"] != "CONFIRMED":
            raise RuntimeError("real booking confirmation did not commit")

    with Session(engine) as session:
        event = session.scalar(
            select(RealtimeOutbox)
            .where(RealtimeOutbox.branch_id == branch_id, RealtimeOutbox.published_at.is_(None))
            .order_by(RealtimeOutbox.created_at.desc())
        )
        if event is None:
            raise RuntimeError("committed booking did not create a pending outbox event")
        event_id = event.id
    with Session(engine) as session:
        # A real failed Redis connection must persist retry state without published_at.
        unavailable = Redis.from_url("redis://127.0.0.1:1/0", socket_connect_timeout=0.2, socket_timeout=0.2)
        failed = OutboxPublisher(
            session, SqlAlchemyOutboxRepository(session), unavailable, channel=channel
        ).publish_batch()
        unavailable.close()
        event = session.get(RealtimeOutbox, event_id)
        if failed.deferred != 1 or event.retry_count != 1 or event.published_at is not None:
            raise RuntimeError("failed Redis publication did not retain a scheduled retry")
        retry_at = event.next_attempt_at

    delay = max(0.0, (retry_at - datetime.now(timezone.utc)).total_seconds())
    time.sleep(delay + 0.1)
    with Session(engine) as session:
        real_client = Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=3, socket_timeout=3)
        result = OutboxPublisher(
            session, SqlAlchemyOutboxRepository(session), real_client, channel=channel
        ).publish_batch()
        real_client.close()
    with Session(engine) as session:
        event = session.get(RealtimeOutbox, event_id)
        if result.published != 1 or event.published_at is None:
            raise RuntimeError("retry was not published to the running Redis server")
        retry_count = event.retry_count

    return {
        "branch_id": str(branch_id),
        "booking_id": str(booking_id),
        "event_id": str(event_id),
        "booking_status": "CONFIRMED",
        "rollback_left_no_event": True,
        "redis_failure_deferred": True,
        "retry_count": retry_count,
        "real_redis_publish_succeeded": True,
    }


def availability_snapshot(engine, booking_id: UUID):
    with Session(engine) as session:
        booking = session.get(Booking, booking_id)
        if booking is None or booking.status != "CONFIRMED":
            raise RuntimeError("availability resync requires the committed confirmed booking")
        branch_id = booking.branch_id
        table_id = booking.table_id
        start_at, end_at = booking.start_at, booking.end_at
    with TestClient(app) as client:
        response = client.get(
            f"/api/v1/branches/{branch_id}/availability",
            params={"start_at": start_at.isoformat(), "end_at": end_at.isoformat(), "guest_count": 2},
        )
    if response.status_code != 200:
        raise RuntimeError("REST availability resynchronization request failed")
    available_ids = [item["id"] for item in response.json()["tables"]]
    return {
        "branch_id": str(branch_id),
        "confirmed_table_id": str(table_id),
        "confirmed_table_absent_from_available_snapshot": str(table_id) not in available_ids,
    }


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    prepare_parser = sub.add_parser("prepare")
    prepare_parser.add_argument("--branch-id", type=UUID)
    prepare_parser.add_argument("--start-offset-days", type=int, default=0)
    publish_parser = sub.add_parser("publish")
    publish_parser.add_argument("booking_id", type=UUID)
    publish_parser.add_argument("--channel", required=True)
    snapshot_parser = sub.add_parser("snapshot")
    snapshot_parser.add_argument("booking_id", type=UUID)
    args = parser.parse_args()
    engine = test_engine()
    try:
        result = (
            prepare(engine, args.branch_id, start_offset_days=args.start_offset_days)
            if args.action == "prepare"
            else publish_booking(engine, args.booking_id, args.channel)
            if args.action != "snapshot"
            else availability_snapshot(engine, args.booking_id)
        )
        print(json.dumps(result, separators=(",", ":")))
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        frames = [
            {"file": Path(frame.filename).name, "line": frame.lineno, "function": frame.name}
            for frame in traceback.extract_tb(error.__traceback__)[-4:]
        ]
        original = getattr(error, "orig", None)
        print(json.dumps({
            "ok": False,
            "error_type": type(error).__name__,
            "database_error_code": getattr(original, "sqlstate", None),
            "frames": frames,
        }), file=sys.stderr)
        raise SystemExit(1)
