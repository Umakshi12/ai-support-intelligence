from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.knowledge import KnowledgePreviewResponse
from app.services.knowledge_ingestion import ingest_upload
from app.services.knowledge_repository import create_source, get_source, list_sources, soft_delete_source

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge"])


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
