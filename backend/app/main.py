from fastapi import FastAPI

from app.core.rate_limit import SensitiveRouteRateLimitMiddleware

from app.core.config import settings
from app.core.database import Base, engine
from app.models import KnowledgeChunkRecord, KnowledgeSource
from app.models.identity import RevokedAccessToken, UserAccount, UserInvitation
from app.models.review import AnswerDraftRecord, ReviewAuditEvent
from app.api.routes.auth import router as auth_router
from app.api.routes.tickets import router as tickets_router
from app.api.routes.knowledge import router as knowledge_router
from app.api.routes.users import router as users_router
from app.api.routes.reviews import router as reviews_router

# Ensure the local development schema exists even when the app is imported by test clients.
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
