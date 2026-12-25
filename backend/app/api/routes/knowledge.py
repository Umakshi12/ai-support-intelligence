import uuid
import hashlib
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.identity import UserAccount
from app.models.review import AnswerDraftRecord, ReviewAuditEvent
from app.schemas.answer import AnswerDraftRequest, AnswerDraftResponse
from app.schemas.knowledge import KnowledgePreviewResponse
from app.services.answer_generation import create_answer_draft
from app.services.audit_chain import append_review_audit_event
from app.services.knowledge_ingestion import ingest_upload
from app.services.knowledge_repository import create_source, get_source, list_sources, soft_delete_source
from app.services.retrieval import index_knowledge, search_knowledge

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge"])


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    strategy: str = Field(default="hybrid", pattern="^(semantic|lexical|hybrid)$")


@router.post("/preview", response_model=KnowledgePreviewResponse)
async def preview_knowledge_document(file: UploadFile = File(...)):
    """Parse and chunk a document without persisting or indexing its contents."""
    return await ingest_upload(file)


@router.post("/sources", status_code=201)
async def upload_knowledge_source(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    """Persist a source inside the authenticated user's tenant."""
    return await create_source(db, user.tenant_id, file)


@router.get("/sources")
def get_knowledge_sources(
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    return {"items": list_sources(db, user.tenant_id)}


@router.get("/sources/{source_id}")
def get_knowledge_source(
    source_id: str,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    return get_source(db, user.tenant_id, source_id)


@router.delete("/sources/{source_id}")
def delete_knowledge_source(
    source_id: str,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    return soft_delete_source(db, user.tenant_id, source_id)


@router.post("/index")
def index_knowledge_sources(
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    """Create missing local embeddings only for the authenticated tenant."""
    return index_knowledge(db, user.tenant_id)


@router.post("/search")
def search_knowledge_sources(
    request: KnowledgeSearchRequest,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    """Search only chunks belonging to the authenticated tenant."""
    return search_knowledge(db, user.tenant_id, request.query, request.top_k, request.strategy)


@router.post("/draft", response_model=AnswerDraftResponse)
def draft_knowledge_answer(
    request: AnswerDraftRequest,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    """Create a tenant-scoped draft. This endpoint never sends customer messages."""
    result = create_answer_draft(db, user.tenant_id, request.query, request.top_k, request.strategy)
    draft_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    answer_text = result.answer
    db.add(AnswerDraftRecord(
        id=draft_id,
        tenant_id=user.tenant_id,
        created_by_user_id=user.id,
        query=result.query,
        original_answer=answer_text,
        current_answer=answer_text,
        evidence_status=result.evidence_status,
        citations=[citation.model_dump() for citation in result.citations],
        evidence_snapshot=result.evidence_snapshot,
        retrieval_strategy=result.retrieval_strategy,
        generation_provider=result.generation_provider,
        generation_model=result.generation_model,
        escalation_required=result.escalation_required,
        escalation_reason=result.escalation_reason,
        review_status="pending_review",
        created_at=now,
        updated_at=now,
    ))
    append_review_audit_event(db, ReviewAuditEvent(
        id=str(uuid.uuid4()),
        tenant_id=user.tenant_id,
        draft_id=draft_id,
        actor_user_id=user.id,
        event_type="created",
        previous_status=None,
        new_status="pending_review",
        previous_content_sha256=None,
        new_content_sha256=hashlib.sha256(answer_text.encode("utf-8")).hexdigest(),
        content_snapshot=answer_text,
        event_metadata={"generation_provider": result.generation_provider, "generation_model": result.generation_model},
        created_at=now,
    ))
    db.commit()
    result.draft_id = draft_id
    return result
