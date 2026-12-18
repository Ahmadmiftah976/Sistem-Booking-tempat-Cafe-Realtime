"""Independent PostgreSQL connections prove row-lock concurrency and worker safety."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.business_logic.booking_container import build_booking_services
from app.data_access.models import (
    Booking,
    BookingItem,
    Branch,
    CafeTable,
    MenuItem,
    Organization,
    Payment,
    RealtimeOutbox,
    User,
)
from app.presentation.booking_schemas import BookingCreateIn, MenuSelectionIn


def make_committed_graph(engine):
    suffix = uuid4().hex
    session = Session(engine)
    owner = User(name="Concurrent Owner", email=f"owner-{suffix}@example.test", password_hash="test")
    users = [
        User(name=f"Concurrent Customer {i}", email=f"c{i}-{suffix}@example.test", password_hash="test")
        for i in range(2)
    ]
    organization = Organization(name=f"Concurrent Org {suffix}", owner=owner)
    branch = Branch(organization=organization, name="Concurrent Branch", address="Makassar", timezone="UTC")
    table = CafeTable(branch=branch, table_code="C-01", capacity=4)
    menu = MenuItem(branch=branch, name="Coffee", price=25000)
    session.add_all([owner, *users, organization, branch, table, menu])
    session.commit()
    result = {
        "owner_id": owner.id,
        "customer_ids": [user.id for user in users],
        "organization_id": organization.id,
        "branch_id": branch.id,
        "table_id": table.id,
        "menu_id": menu.id,
    }
    session.close()
    return result


def create_pending(engine, graph, customer_id, start_at):
    session = Session(engine)
    try:
        payload = BookingCreateIn(
            branch_id=graph["branch_id"],
            table_id=graph["table_id"],
            guest_count=2,
            start_at=start_at,
            end_at=start_at + timedelta(hours=2),
            items=[MenuSelectionIn(menu_item_id=graph["menu_id"], quantity=2)],
        )
        return build_booking_services(session).bookings.create(customer_id, payload)
    finally:
        session.close()


def cleanup_graph(engine, graph):
    session = Session(engine)
    try:
        booking_ids = select(Booking.id).where(Booking.customer_id.in_(graph["customer_ids"]))
        session.execute(delete(RealtimeOutbox).where(RealtimeOutbox.branch_id == graph["branch_id"]))
        session.execute(delete(Payment).where(Payment.booking_id.in_(booking_ids)))
        session.execute(delete(BookingItem).where(BookingItem.booking_id.in_(booking_ids)))
        session.execute(delete(Booking).where(Booking.id.in_(booking_ids)))
        session.execute(delete(MenuItem).where(MenuItem.branch_id == graph["branch_id"]))
        session.execute(delete(CafeTable).where(CafeTable.branch_id == graph["branch_id"]))
        session.execute(delete(Branch).where(Branch.id == graph["branch_id"]))
        session.execute(delete(Organization).where(Organization.id == graph["organization_id"]))
        session.execute(delete(User).where(User.id.in_([graph["owner_id"], *graph["customer_ids"]])))
        session.commit()
    finally:
        session.close()


def test_postgres_concurrent_confirmations_never_double_book(test_engine):
    graph = make_committed_graph(test_engine)
    try:
        start = datetime.now(timezone.utc) + timedelta(days=3)
        first = create_pending(test_engine, graph, graph["customer_ids"][0], start)
        second = create_pending(test_engine, graph, graph["customer_ids"][1], start)
        barrier = Barrier(2)

        def confirm(payment_id, customer_id):
            session = Session(test_engine)
            try:
                services = build_booking_services(session)
                barrier.wait(timeout=10)
                return services.payments.simulate(payment_id, customer_id, "SUCCESS")
            finally:
                session.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [
                pool.submit(confirm, first["payment"]["id"], graph["customer_ids"][0]),
                pool.submit(confirm, second["payment"]["id"], graph["customer_ids"][1]),
            ]
            outcomes = [future.result(timeout=30) for future in futures]

        assert sorted(result["status"] for result in outcomes) == ["REJECTED", "SUCCESS"]
        with Session(test_engine) as session:
            bookings = list(session.scalars(select(Booking).where(Booking.id.in_([first["id"], second["id"]]))))
            confirmed = [booking for booking in bookings if booking.status == "CONFIRMED"]
            rejected = [booking for booking in bookings if booking.status == "REJECTED"]
            assert len(confirmed) == 1
            assert len(rejected) == 1
            assert session.scalar(select(Payment.transaction_reference).where(Payment.status == "SUCCESS"))
            assert session.scalar(select(RealtimeOutbox.id).where(RealtimeOutbox.event_type == "BOOKING_CONFIRMED", RealtimeOutbox.branch_id == graph["branch_id"]))
    finally:
        cleanup_graph(test_engine, graph)


def test_expiration_worker_is_idempotent_and_safe_with_two_workers(test_engine):
    graph = make_committed_graph(test_engine)
    try:
        start = datetime.now(timezone.utc) + timedelta(days=4)
        booking = create_pending(test_engine, graph, graph["customer_ids"][0], start)
        with Session(test_engine) as session:
            payment = session.get(Payment, booking["payment"]["id"])
            payment.deadline_at = datetime.now(timezone.utc) - timedelta(seconds=2)
            session.commit()

        barrier = Barrier(2)

        def process_batch():
            session = Session(test_engine)
            try:
                worker = build_booking_services(session).expiration
                barrier.wait(timeout=10)
                return worker.process_due()
            finally:
                session.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(process_batch) for _ in range(2)]
            processed = sum(future.result(timeout=30) for future in futures)
        assert processed == 1
        with Session(test_engine) as session:
            assert session.get(Booking, booking["id"]).status == "EXPIRED"
            assert session.get(Payment, booking["payment"]["id"]).status == "EXPIRED"
            assert session.scalar(select(RealtimeOutbox.id).where(RealtimeOutbox.event_type == "BOOKING_EXPIRED", RealtimeOutbox.branch_id == graph["branch_id"]))
            assert build_booking_services(session).expiration.process_due() == 0
    finally:
        cleanup_graph(test_engine, graph)


def test_expiration_worker_never_expires_successful_payment(test_engine):
    graph = make_committed_graph(test_engine)
    try:
        start = datetime.now(timezone.utc) + timedelta(days=5)
        booking = create_pending(test_engine, graph, graph["customer_ids"][0], start)
        with Session(test_engine) as session:
            service = build_booking_services(session)
            service.payments.simulate(booking["payment"]["id"], graph["customer_ids"][0], "SUCCESS")
        with Session(test_engine) as session:
            payment = session.get(Payment, booking["payment"]["id"])
            payment.deadline_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            session.commit()
            assert build_booking_services(session).expiration.process_due() == 0
            assert session.get(Payment, payment.id).status == "SUCCESS"
            assert session.get(Booking, booking["id"]).status == "CONFIRMED"
    finally:
        cleanup_graph(test_engine, graph)
