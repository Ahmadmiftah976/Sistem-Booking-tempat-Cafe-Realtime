"""SQLAlchemy repository for permanent audit_logs persistence."""

from typing import Any
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.business_logic.audit_log import IAuditRepository, LogEntry, sanitize_endpoint
from app.data_access.models import AuditLog


class SqlAlchemyAuditRepository(IAuditRepository):
    def __init__(self, session: Session) -> None:
        self.session = session

    def save(
        self,
        *,
        entry: LogEntry,
        action: str,
        user_id: UUID | None = None,
    ) -> None:
        safe_endpoint = sanitize_endpoint(str(entry.endpoint))
        row = AuditLog(
            user_id=user_id,
            ip_address=(entry.ip_address or None)[:45] if entry.ip_address else None,
            endpoint=safe_endpoint,
            status_code=int(entry.status_code),
            action=action[:100],
        )
        self.session.add(row)
        self.session.commit()

    def list_recent(self, limit: int = 50) -> list[dict[str, Any]]:
        rows = self.session.scalars(
            select(AuditLog).order_by(desc(AuditLog.created_at)).limit(max(1, min(limit, 200)))
        ).all()
        return [
            {
                "id": str(row.id),
                "user_id": str(row.user_id) if row.user_id else None,
                "ip_address": row.ip_address,
                "endpoint": row.endpoint,
                "status_code": row.status_code,
                "action": row.action,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ]
