"""Immutable audit log structures and tracker interface (Materi 1 & 2 SOLID)."""

from abc import ABC, abstractmethod
from collections import Counter, defaultdict, deque
from collections import namedtuple
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

# Immutable record as required by practical material 1.
LogEntry = namedtuple("LogEntry", ["ip_address", "endpoint", "status_code"])

# Ensure sensitive fields are never recorded in audit actions/endpoints.
_SENSITIVE_MARKERS = ("password", "token", "secret", "authorization")


def sanitize_endpoint(endpoint: str) -> str:
    """Strip query parameters that might carry sensitive values."""
    clean = endpoint.split("?", 1)[0].strip()[:500]
    lower = clean.lower()
    if any(marker in lower for marker in _SENSITIVE_MARKERS):
        return "/[redacted]"
    return clean or "/"


class ILogTracker(ABC):
    """Abstract interface for recording and summarizing HTTP/audit log entries."""

    @abstractmethod
    def record_log(self, entry: LogEntry) -> None:
        """Record a single immutable LogEntry."""

    @abstractmethod
    def get_frequency_by_status(self) -> dict[int, int]:
        """Return frequency mapping of HTTP status code to count."""


class MemoryLogTracker(ILogTracker):
    """In-memory tracker demonstrating namedtuple, Counter, defaultdict, and set.

    Complements (never replaces) permanent persistence in PostgreSQL ``audit_logs``.
    """

    def __init__(self, max_history: int = 200) -> None:
        self._status_counts: Counter[int] = Counter()
        self._endpoints_by_status: dict[int, list[str]] = defaultdict(list)
        self._unique_ips: set[str] = set()
        self._history: deque[dict[str, Any]] = deque(maxlen=max_history)
        self._total_requests = 0

    def record_log(self, entry: LogEntry) -> None:
        if not isinstance(entry.status_code, int):
            raise TypeError("status_code must be an integer")
        ip = (entry.ip_address or "unknown").strip()[:45]
        endpoint = sanitize_endpoint(str(entry.endpoint))
        status = int(entry.status_code)

        self._total_requests += 1
        self._status_counts[status] += 1
        self._endpoints_by_status[status].append(endpoint)
        self._unique_ips.add(ip)
        self._history.appendleft(
            {
                "ip_address": ip,
                "endpoint": endpoint,
                "status_code": status,
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    def get_frequency_by_status(self) -> dict[int, int]:
        """Return counts per status code, always including 200, 404, and 500 keys."""
        result = {200: 0, 404: 0, 500: 0}
        result.update(dict(self._status_counts))
        return dict(sorted(result.items()))

    def get_endpoints_by_status(self) -> dict[int, list[str]]:
        return {
            status: list(dict.fromkeys(endpoints))
            for status, endpoints in sorted(self._endpoints_by_status.items())
        }

    def get_unique_ips(self) -> list[str]:
        return sorted(self._unique_ips)

    def summary(self) -> dict[str, Any]:
        return {
            "total_requests": self._total_requests,
            "frequency_by_status": self.get_frequency_by_status(),
            "endpoints_by_status": self.get_endpoints_by_status(),
            "unique_ips": self.get_unique_ips(),
            "unique_ip_count": len(self._unique_ips),
            "recent_history": list(self._history)[:50],
        }


class IAuditRepository(ABC):
    """Repository abstraction for permanent audit log persistence."""

    @abstractmethod
    def save(
        self,
        *,
        entry: LogEntry,
        action: str,
        user_id: UUID | None = None,
    ) -> None:
        """Persist an audit log row."""

    @abstractmethod
    def list_recent(self, limit: int = 50) -> list[dict[str, Any]]:
        """Fetch most recent persisted audit logs."""


# Process-wide tracker shared by middleware and audit summary route.
memory_log_tracker = MemoryLogTracker()
