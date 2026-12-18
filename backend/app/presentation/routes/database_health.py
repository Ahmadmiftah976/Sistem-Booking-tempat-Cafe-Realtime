"""Database readiness endpoint."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.data_access.database import get_session

router = APIRouter(tags=["health"])


@router.get("/health/ready")
def readiness(session: Session = Depends(get_session)) -> dict[str, str]:
    """Check database connectivity; return a safe response without DSN details."""
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail={"status": "not_ready", "database": "unavailable"},
        ) from exc
    return {"status": "ok", "database": "ready"}
