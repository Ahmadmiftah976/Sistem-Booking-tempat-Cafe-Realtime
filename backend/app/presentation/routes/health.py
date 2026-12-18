"""Process-level health endpoints."""

from fastapi import APIRouter

from app.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def liveness() -> dict[str, str]:
    """Report that the API process is running (does not check dependencies)."""
    return {"status": "ok", "environment": get_settings().app_env}
