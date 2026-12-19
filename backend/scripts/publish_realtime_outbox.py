"""Publish committed realtime outbox events to Redis Pub/Sub."""
import argparse
from datetime import datetime, timezone
import json
import logging
import sys
from pathlib import Path
from threading import Event

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import redis

from app.business_logic.outbox_publisher import OutboxPublisher
from app.config import get_settings
from app.data_access.database import get_session_factory
from app.data_access.repositories.outbox_repository import SqlAlchemyOutboxRepository


class JsonLogFormatter(logging.Formatter):
    _fields = (
        "event_id",
        "event_type",
        "retry_count",
        "retry_after_seconds",
        "error_type",
    )

    def format(self, record: logging.LogRecord) -> str:
        document = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "service_name": "cafeseat-outbox-publisher",
            "level": record.levelname,
            "message": record.getMessage(),
        }
        for field in self._fields:
            value = getattr(record, field, None)
            if value is not None:
                document[field] = value
        return json.dumps(document, separators=(",", ":"))


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish CafeSeat realtime outbox events")
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--once", action="store_true", help="process one batch and exit")
    parser.add_argument("--poll-interval", type=float, default=1.0)
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 1000 or args.poll_interval <= 0:
        parser.error("batch size must be 1..1000 and poll interval must be positive")

    configure_logging()
    settings = get_settings()
    if not settings.redis_url:
        parser.error("REDIS_URL must be configured for the outbox publisher")
    client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_timeout=2)
    stop = Event()
    try:
        while not stop.is_set():
            session = get_session_factory()()
            try:
                result = OutboxPublisher(
                    session,
                    SqlAlchemyOutboxRepository(session),
                    client,
                    channel=settings.redis_events_channel,
                ).publish_batch(args.batch_size)
            except Exception as exc:
                logging.getLogger(__name__).error(
                    "outbox batch failed",
                    extra={"error_type": type(exc).__name__},
                )
                result = None
            finally:
                session.close()
            if args.once:
                break
            if result is None or result.candidates == 0 or result.deferred:
                stop.wait(args.poll_interval)
    except KeyboardInterrupt:
        stop.set()
    finally:
        client.close()


if __name__ == "__main__":
    main()
