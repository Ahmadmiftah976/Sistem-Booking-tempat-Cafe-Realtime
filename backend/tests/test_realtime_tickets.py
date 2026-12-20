from datetime import datetime, timezone
from uuid import uuid4

from app.business_logic.realtime_tickets import RealtimeTicketStore


def test_realtime_ticket_is_branch_scoped_short_lived_and_one_use():
    store = RealtimeTicketStore(lifetime_seconds=60)
    now = datetime(2026, 12, 20, tzinfo=timezone.utc)
    branch_id, other_branch_id = uuid4(), uuid4()
    ticket, expiry = store.issue(uuid4(), branch_id, "opaque-session-token", now)
    assert ticket.startswith("rt_")
    assert (expiry - now).total_seconds() == 60
    assert store.consume(ticket, other_branch_id, now) is None
    scoped_ticket, _ = store.issue(uuid4(), branch_id, "opaque-session-token", now)
    result = store.consume(scoped_ticket, branch_id, now)
    assert result is not None and result.branch_id == branch_id
    assert store.consume(scoped_ticket, branch_id, now) is None


def test_realtime_ticket_expires_at_boundary():
    store = RealtimeTicketStore(lifetime_seconds=60)
    now = datetime(2026, 12, 20, tzinfo=timezone.utc)
    branch_id = uuid4()
    ticket, _ = store.issue(uuid4(), branch_id, "opaque-session-token", now)
    assert store.consume(ticket, branch_id, now.replace(minute=1)) is None
