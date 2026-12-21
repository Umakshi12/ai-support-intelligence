from fastapi import APIRouter, File, UploadFile

from app.schemas.knowledge import KnowledgePreviewResponse
from app.services.knowledge_ingestion import ingest_upload

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge"])


@router.post("/preview", response_model=KnowledgePreviewResponse)
async def preview_knowledge_document(file: UploadFile = File(...)):
    """Parse and chunk a document without persisting or indexing its contents."""
    return await ingest_upload(file)
