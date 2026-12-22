from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.answer import AnswerDraftRequest, AnswerDraftResponse
from app.schemas.knowledge import KnowledgePreviewResponse
from app.services.answer_generation import create_answer_draft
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
    tenant_id: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Persist a versioned source and its chunks for the supplied development tenant."""
    return await create_source(db, tenant_id, file)


@router.get("/sources")
def get_knowledge_sources(tenant_id: str, db: Session = Depends(get_db)):
    return {"items": list_sources(db, tenant_id)}


@router.get("/sources/{source_id}")
def get_knowledge_source(source_id: str, tenant_id: str, db: Session = Depends(get_db)):
    return get_source(db, tenant_id, source_id)


@router.delete("/sources/{source_id}")
def delete_knowledge_source(source_id: str, tenant_id: str, db: Session = Depends(get_db)):
    return soft_delete_source(db, tenant_id, source_id)


@router.post("/index")
def index_knowledge_sources(tenant_id: str, db: Session = Depends(get_db)):
    """Create missing local embeddings for active chunks in a tenant."""
    return index_knowledge(db, tenant_id)


@router.post("/search")
def search_knowledge_sources(
    request: KnowledgeSearchRequest,
    tenant_id: str,
    db: Session = Depends(get_db),
):
    """Search active tenant chunks using semantic, lexical or hybrid ranking."""
    return search_knowledge(db, tenant_id, request.query, request.top_k, request.strategy)



@router.post("/draft", response_model=AnswerDraftResponse)
def draft_knowledge_answer(
    request: AnswerDraftRequest,
    tenant_id: str,
    db: Session = Depends(get_db),
):
    """Create an evidence-grounded draft. This endpoint never sends customer messages."""
    return create_answer_draft(
        db,
        tenant_id,
        request.query,
        request.top_k,
        request.strategy,
    )
