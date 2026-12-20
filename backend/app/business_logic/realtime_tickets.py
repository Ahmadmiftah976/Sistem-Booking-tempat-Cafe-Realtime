"""Process-local, one-use, short-lived tickets for the Socket.IO handshake."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import secrets
from threading import Lock
from uuid import UUID


@dataclass(frozen=True)
class RealtimeTicket:
    user_id: UUID
    branch_id: UUID
    session_token: str
    expires_at: datetime


class RealtimeTicketStore:
    def __init__(self, lifetime_seconds: int = 60):
        self.lifetime_seconds = lifetime_seconds
        self._tickets: dict[str, RealtimeTicket] = {}
        self._lock = Lock()

    def issue(self, user_id: UUID, branch_id: UUID, session_token: str, now: datetime | None = None) -> tuple[str, datetime]:
        current = now or datetime.now(timezone.utc)
        expires_at = current + timedelta(seconds=self.lifetime_seconds)
        value = "rt_" + secrets.token_urlsafe(32)
        with self._lock:
            self._prune(current)
            self._tickets[value] = RealtimeTicket(user_id, branch_id, session_token, expires_at)
        return value, expires_at

    def consume(self, value: str, branch_id: UUID, now: datetime | None = None) -> RealtimeTicket | None:
        current = now or datetime.now(timezone.utc)
        with self._lock:
            ticket = self._tickets.pop(value, None)
        if ticket is None or ticket.expires_at <= current or ticket.branch_id != branch_id:
            return None
        return ticket

    def _prune(self, now: datetime) -> None:
        for value, ticket in list(self._tickets.items()):
            if ticket.expires_at <= now:
                self._tickets.pop(value, None)


realtime_tickets = RealtimeTicketStore()
