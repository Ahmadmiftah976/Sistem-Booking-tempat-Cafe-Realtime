"""Bearer-authenticated endpoints used by the separate Socket.IO process."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.data_access.database import get_session
from app.data_access.models import Branch, BranchMembership, User
from app.presentation.realtime_schemas import (
    RealtimeBranchAuthorizationIn,
    RealtimeBranchAuthorizationOut,
    RealtimeSessionOut,
)
from app.presentation.routes.auth_master_data import current_user

router = APIRouter(prefix="/api/v1/realtime", tags=["realtime authorization"])


@router.get("/session", response_model=RealtimeSessionOut)
def realtime_session(user: User = Depends(current_user)):
    """Validate the existing CafeSeat session without exposing token material."""
    return {"user_id": user.id}


@router.post("/authorize-branch", response_model=RealtimeBranchAuthorizationOut)
def authorize_realtime_branch(
    payload: RealtimeBranchAuthorizationIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_session),
):
    branch = db.scalar(
        select(Branch)
        .options(joinedload(Branch.organization))
        .where(Branch.id == payload.branch_id)
    )
    if branch is None or not branch.is_active or not branch.organization.is_active:
        raise HTTPException(404, "Branch not found")

    if branch.organization.owner_id == user.id:
        scope = "OWNER"
    else:
        membership_role = db.scalar(
            select(BranchMembership.role).where(
                BranchMembership.user_id == user.id,
                BranchMembership.branch_id == branch.id,
            )
        )
        if membership_role in {"STAFF", "BRANCH_ADMIN"}:
            scope = membership_role
        else:
            # Authenticated users may receive only public availability events.
            scope = "PUBLIC"
    return {
        "user_id": user.id,
        "branch_id": branch.id,
        "access_scope": scope,
    }
