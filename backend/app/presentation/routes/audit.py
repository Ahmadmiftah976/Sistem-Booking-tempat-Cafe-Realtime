"""Audit log summary endpoint for OWNER/BRANCH_ADMIN (Materi 1 & 5)."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.business_logic.audit_log import memory_log_tracker
from app.data_access.database import get_session
from app.data_access.models import BranchMembership, Organization, User
from app.data_access.repositories.audit_repository import SqlAlchemyAuditRepository
from app.presentation.routes.auth_master_data import current_user

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


def _require_audit_viewer(user: User, db: Session) -> None:
    owns_org = db.scalar(
        select(Organization.id).where(Organization.owner_id == user.id, Organization.is_active.is_(True))
    )
    if owns_org is not None:
        return
    is_admin = db.scalar(
        select(BranchMembership.id).where(
            BranchMembership.user_id == user.id,
            BranchMembership.role == "BRANCH_ADMIN",
        )
    )
    if is_admin is None:
        raise HTTPException(403, "Owner or branch admin access required")


@router.get("/summary")
def get_audit_summary(
    limit: int = Query(default=50, ge=1, le=200),
    user: User = Depends(current_user),
    db: Session = Depends(get_session),
):
    _require_audit_viewer(user, db)
    repo = SqlAlchemyAuditRepository(db)
    summary = memory_log_tracker.summary()
    summary["persisted_logs"] = repo.list_recent(limit=limit)
    return summary
