"""Bearer-authenticated endpoints used by the separate Socket.IO process."""
import hmac
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.data_access.database import get_session
from app.data_access.models import Branch, BranchMembership, User
from app.business_logic.realtime_tickets import realtime_tickets
from app.business_logic.security import authenticate, enforce_rate_limit
from app.config import get_settings
from app.presentation.realtime_schemas import (
    RealtimeBranchAuthorizationIn,
    RealtimeBranchAuthorizationOut,
    RealtimeSessionOut,
    RealtimeTicketConsumeOut,
    RealtimeTicketIn,
    RealtimeTicketOut,
)
from app.presentation.routes.auth_master_data import current_user, require_branch

router = APIRouter(prefix="/api/v1/realtime", tags=["realtime authorization"])


@router.get("/session", response_model=RealtimeSessionOut)
def realtime_session(user: User = Depends(current_user)):
    """Validate the existing CafeSeat session without exposing token material."""
    return {"user_id": user.id}


@router.post("/ticket", response_model=RealtimeTicketOut)
def issue_realtime_ticket(
    payload: RealtimeBranchAuthorizationIn,
    authorization: str | None = Header(default=None),
    user: User = Depends(current_user),
    db: Session = Depends(get_session),
):
    require_branch(db, user, payload.branch_id, {"STAFF", "BRANCH_ADMIN"})
    if not enforce_rate_limit(f"realtime-ticket:{user.id}", limit=20):
        raise HTTPException(429, "Too many realtime ticket requests")
    configured_secret = get_settings().realtime_ticket_consumer_secret
    if configured_secret is None or len(configured_secret.get_secret_value()) < 32:
        raise HTTPException(503, "Realtime ticket consumer is not configured")
    session_token = (authorization or "")[7:].strip()
    ticket, expires_at = realtime_tickets.issue(user.id, payload.branch_id, session_token)
    return {"ticket": ticket, "branch_id": payload.branch_id, "expires_at": expires_at}


@router.post("/ticket/consume", response_model=RealtimeTicketConsumeOut)
def consume_realtime_ticket(
    payload: RealtimeTicketIn,
    consumer_secret: str | None = Header(default=None, alias="X-Realtime-Consumer-Secret"),
    db: Session = Depends(get_session),
):
    configured = get_settings().realtime_ticket_consumer_secret
    if configured is None or len(configured.get_secret_value()) < 32 or not consumer_secret or not hmac.compare_digest(consumer_secret, configured.get_secret_value()):
        raise HTTPException(401, "Invalid realtime consumer")
    if len(payload.ticket) < 40 or len(payload.ticket) > 200:
        raise HTTPException(401, "Invalid or expired realtime ticket")
    ticket = realtime_tickets.consume(payload.ticket, payload.branch_id)
    if ticket is None:
        raise HTTPException(401, "Invalid or expired realtime ticket")
    user = authenticate(db, ticket.session_token)
    if user is None or user.id != ticket.user_id:
        raise HTTPException(401, "Invalid or expired realtime ticket")
    require_branch(db, user, ticket.branch_id, {"STAFF", "BRANCH_ADMIN"})
    return {"user_id": user.id, "branch_id": ticket.branch_id, "session_token": ticket.session_token}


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
