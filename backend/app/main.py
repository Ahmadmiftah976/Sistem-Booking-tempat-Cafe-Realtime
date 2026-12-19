"""CafeSeat API application entry point."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.business_logic.booking_errors import DomainError
from app.presentation.routes.booking import router as booking_router
from app.presentation.routes.database_health import router as database_health_router
from app.presentation.routes.health import router as health_router
from app.presentation.routes.realtime import router as realtime_router
from app.presentation.routes.auth_master_data import router as auth_master_data_router

app = FastAPI(
    title="CafeSeat API",
    description="API for multi-branch cafe bookings and seat availability.",
    version="0.1.0",
)
app.include_router(health_router)
app.include_router(database_health_router)
app.include_router(auth_master_data_router)
app.include_router(booking_router)
app.include_router(realtime_router)


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.message},
    )
