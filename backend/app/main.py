"""CafeSeat API application entry point."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.business_logic.audit_log import LogEntry, memory_log_tracker, sanitize_endpoint
from app.business_logic.booking_errors import DomainError
from app.data_access.database import get_session_factory
from app.data_access.repositories.audit_repository import SqlAlchemyAuditRepository
from app.presentation.routes.audit import router as audit_router
from app.presentation.routes.auth_master_data import router as auth_master_data_router
from app.presentation.routes.booking import router as booking_router
from app.presentation.routes.database_health import router as database_health_router
from app.presentation.routes.health import router as health_router
from app.presentation.routes.operations import router as operations_router
from app.presentation.routes.realtime import router as realtime_router
from app.presentation.routes.reviews import router as reviews_router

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
app.include_router(operations_router)
app.include_router(audit_router)
app.include_router(reviews_router)


@app.middleware("http")
async def audit_log_middleware(request: Request, call_next):
    response = await call_next(request)
    ip = request.client.host if request.client else "unknown"
    endpoint = sanitize_endpoint(request.url.path)
    entry = LogEntry(ip_address=ip, endpoint=endpoint, status_code=int(response.status_code))
    memory_log_tracker.record_log(entry)

    # Persist API activity into audit_logs without ever breaking the HTTP response.
    if endpoint.startswith("/api/v1/") and not endpoint.startswith("/api/v1/audit"):
        try:
            session_factory = get_session_factory()
            with session_factory() as db:
                SqlAlchemyAuditRepository(db).save(
                    entry=entry,
                    action=f"{request.method} {endpoint}",
                )
        except Exception:
            pass
    return response


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "message": exc.message},
    )
