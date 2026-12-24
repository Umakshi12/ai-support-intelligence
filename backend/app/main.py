import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.rate_limit import SensitiveRouteRateLimitMiddleware, close_rate_limit_redis

from app.core.config import settings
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
allowed_origins = [origin.strip() for origin in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router)
app.include_router(tickets_router)
app.include_router(knowledge_router)
app.include_router(users_router)
app.include_router(reviews_router)


@app.get("/health", tags=["system"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.version,
    }


@app.on_event("shutdown")
async def close_shared_rate_limit_client():
    await close_rate_limit_redis()
