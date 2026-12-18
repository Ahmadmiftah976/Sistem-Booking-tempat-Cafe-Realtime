"""CafeSeat API application entry point."""

from fastapi import FastAPI

from app.presentation.routes.database_health import router as database_health_router
from app.presentation.routes.health import router as health_router
from app.presentation.routes.auth_master_data import router as auth_master_data_router

app = FastAPI(
    title="CafeSeat API",
    description="API for multi-branch cafe bookings and seat availability.",
    version="0.1.0",
)
app.include_router(health_router)
app.include_router(database_health_router)
app.include_router(auth_master_data_router)
