import logging
import os
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.middleware.cors import CORSMiddleware

from app.core.rate_limit import SensitiveRouteRateLimitMiddleware, close_rate_limit_redis

from app.core.config import settings, validate_runtime_config
from app.core.database import Base, engine
from app.models import KnowledgeChunkRecord, KnowledgeSource
from app.models.identity import RevokedAccessToken, UserAccount, UserInvitation
from app.models.review import AnswerDraftRecord, ReviewAuditEvent
from app.models.ticket import SupportTicket, TicketStatusEvent
from app.api.routes.auth import router as auth_router
from app.api.routes.tickets import router as tickets_router
from app.api.routes.knowledge import router as knowledge_router
from app.api.routes.users import router as users_router
from app.api.routes.reviews import router as reviews_router

logger = logging.getLogger("app.request")


class RequestObservabilityMiddleware(BaseHTTPMiddleware):
    """Attach a safe correlation ID and emit one structured access event per request."""

    async def dispatch(self, request: Request, call_next):
        supplied = request.headers.get("x-request-id", "")
        try:
            request_id = str(uuid.UUID(supplied)) if supplied else str(uuid.uuid4())
        except (ValueError, AttributeError):
            request_id = str(uuid.uuid4())

        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "request_failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                },
            )
            raise

        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request_completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            },
        )
        return response


validate_runtime_config()

# Keep create_all only as a local/test convenience. Deployments should set AUTO_CREATE_SCHEMA=false
# and apply versioned Alembic migrations before starting the API.
if os.getenv("AUTO_CREATE_SCHEMA", "true").strip().lower() in {"1", "true", "yes"}:
    Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description=(
        "AI-assisted SaaS support workflow. Customer-facing responses "
        "require human approval before sending."
    ),
)
app.add_middleware(SensitiveRouteRateLimitMiddleware)
app.add_middleware(RequestObservabilityMiddleware)
allowed_origins = [origin.strip() for origin in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)

app.include_router(auth_router)
app.include_router(tickets_router)
app.include_router(knowledge_router)
app.include_router(users_router)
app.include_router(reviews_router)


@app.get("/health", tags=["system"])
def health_check():
    """Liveness probe: confirms that the API process is responding."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.version,
    }


@app.get("/ready", tags=["system"])
def readiness_check():
    """Readiness probe: confirms the API can reach its configured database."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.exception("readiness_check_failed")
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "service": settings.app_name},
        )
    return {"status": "ready", "service": settings.app_name, "version": settings.version}


@app.on_event("shutdown")
async def close_shared_rate_limit_client():
    await close_rate_limit_redis()
