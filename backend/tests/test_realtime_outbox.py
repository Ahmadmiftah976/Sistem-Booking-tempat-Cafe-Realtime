"""PostgreSQL-backed outbox delivery, retry, visibility and worker locking tests."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
from threading import Event, Lock
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.business_logic.outbox_publisher import EVENT_CHANNEL, OutboxPublisher
from app.data_access.models import Branch, Booking, CafeTable, Organization, RealtimeOutbox, User
from app.data_access.repositories.outbox_repository import SqlAlchemyOutboxRepository


def make_branch(engine):
    suffix = uuid4().hex
    with Session(engine) as session:
        owner = User(name="Outbox Owner", email=f"outbox-{suffix}@example.test", password_hash="test")
        organization = Organization(name=f"Outbox Org {suffix}", owner=owner)
        branch = Branch(organization=organization, name="Outbox Branch", address="Makassar", timezone="UTC")
        table = CafeTable(branch=branch, table_code=f"T-{suffix[:8]}", capacity=4)
        session.add_all([owner, organization, branch, table])
        session.commit()
        return {"owner": owner.id, "organization": organization.id, "branch": branch.id, "table": table.id}


def make_booking_event(engine, graph, *, commit=True, start_offset_days=0):
    session = Session(engine)
    try:
        start_at = datetime.now(timezone.utc) + timedelta(days=2 + start_offset_days)
        booking = Booking(
            booking_code=f"CS-OUTBOX-{uuid4().hex[:12]}",
            customer_id=graph["owner"],
            branch_id=graph["branch"],
            table_id=graph["table"],
            guest_count=2,
            start_at=start_at,
            end_at=start_at + timedelta(hours=2),
            status="CONFIRMED",
        )
        session.add(booking)
        session.flush()
        event = RealtimeOutbox(
            branch_id=graph["branch"],
            event_type="BOOKING_CONFIRMED",
            payload={
                "booking_id": str(booking.id),
                "branch_id": str(graph["branch"]),
                "table_id": str(graph["table"]),
                "booking_code": booking.booking_code,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
        session.add(event)
        session.flush()
        identifiers = {"booking": booking.id, "event": event.id}
        if commit:
            session.commit()
            session.close()
            return identifiers
        return identifiers, session
    except Exception:
        session.close()
        raise


class FakeRedis:
    def __init__(self, *, fail=False, before_publish=None):
        self.fail = fail
        self.before_publish = before_publish
        self.messages = []
        self.lock = Lock()

    def publish(self, channel, message):
        if self.before_publish:
            self.before_publish()
        if self.fail:
            raise ConnectionError("synthetic Redis outage")
        with self.lock:
            self.messages.append((channel, message))
        return 1


def publisher(session, client, *, clock=None):
    return OutboxPublisher(
        session,
        SqlAlchemyOutboxRepository(session),
        client,
        clock=clock,
    )


def test_outbox_is_invisible_before_commit_then_published_once(test_engine):
    graph = make_branch(test_engine)
    ids, source = make_booking_event(test_engine, graph, commit=False)
    redis = FakeRedis()
    worker_session = Session(test_engine)
    try:
        result = publisher(worker_session, redis).publish_batch()
        assert result.candidates == 0
        assert redis.messages == []
    finally:
        worker_session.close()

    source.commit()
    source.close()
    with Session(test_engine) as worker:
        result = publisher(worker, redis).publish_batch()
    assert (result.candidates, result.published, result.deferred) == (1, 1, 0)
    channel, raw = redis.messages[0]
    payload = json.loads(raw)
    assert channel == EVENT_CHANNEL
    assert payload["event_id"] == str(ids["event"])
    assert payload["event"] == "BOOKING_CONFIRMED"
    assert payload["status"] == "RESERVED"
    assert payload["refresh_required"] is True
    assert "booking_id" not in payload
    assert "booking_code" not in payload
    assert "payment_id" not in payload
    with Session(test_engine) as verify:
        row = verify.get(RealtimeOutbox, ids["event"])
        assert row.published_at is not None
        assert row.next_attempt_at is None


def test_redis_failure_is_deferred_with_backoff_then_retried(test_engine):
    graph = make_branch(test_engine)
    ids = make_booking_event(test_engine, graph)
    now = datetime.now(timezone.utc)
    failed_redis = FakeRedis(fail=True)
    with Session(test_engine) as worker:
        first = publisher(worker, failed_redis, clock=lambda: now).publish_batch()
    assert (first.candidates, first.published, first.deferred) == (1, 0, 1)
    with Session(test_engine) as verify:
        row = verify.get(RealtimeOutbox, ids["event"])
        assert row.published_at is None
        assert row.retry_count == 1
        assert row.next_attempt_at == now + timedelta(seconds=2)

    recovered_redis = FakeRedis()
    with Session(test_engine) as worker:
        too_early = publisher(worker, recovered_redis, clock=lambda: now + timedelta(seconds=1)).publish_batch()
    assert too_early.candidates == 0
    with Session(test_engine) as worker:
        retried = publisher(worker, recovered_redis, clock=lambda: now + timedelta(seconds=2)).publish_batch()
    assert retried.published == 1
    with Session(test_engine) as verify:
        row = verify.get(RealtimeOutbox, ids["event"])
        assert row.retry_count == 1
        assert row.published_at is not None


def test_skip_locked_workers_claim_distinct_events(test_engine):
    graph = make_branch(test_engine)
    first = make_booking_event(test_engine, graph)
    second = make_booking_event(test_engine, graph, start_offset_days=1)
    first_started = Event()
    release_first = Event()
    ids = set()
    ids_lock = Lock()

    def gated_publish(channel, message):
        event_id = json.loads(message)["event_id"]
        with ids_lock:
            ids.add(event_id)
            is_first = len(ids) == 1
        if is_first:
            first_started.set()
            assert release_first.wait(timeout=10)
        return 1

    redis = FakeRedis(before_publish=lambda: None)
    redis.publish = gated_publish

    def run_worker():
        with Session(test_engine) as session:
            return publisher(session, redis).publish_batch(batch_size=1)

    with ThreadPoolExecutor(max_workers=2) as pool:
        one = pool.submit(run_worker)
        assert first_started.wait(timeout=10)
        two = pool.submit(run_worker)
        second_result = two.result(timeout=10)
        release_first.set()
        first_result = one.result(timeout=10)

    assert first_result.published == 1
    assert second_result.published == 1
    assert len(ids) == 2
    with Session(test_engine) as verify:
        rows = list(verify.scalars(select(RealtimeOutbox).where(RealtimeOutbox.id.in_([first["event"], second["event"]]))))
        assert all(row.published_at is not None for row in rows)


def test_rollback_removes_outbox_event_before_publisher_can_see_it(test_engine):
    graph = make_branch(test_engine)
    ids, source = make_booking_event(test_engine, graph, commit=False)
    redis = FakeRedis()
    with Session(test_engine) as worker:
        before_rollback = publisher(worker, redis).publish_batch()
    assert before_rollback.candidates == 0
    source.rollback()
    source.close()
    with Session(test_engine) as worker:
        result = publisher(worker, redis).publish_batch()
    assert result.candidates == 0
    assert redis.messages == []
