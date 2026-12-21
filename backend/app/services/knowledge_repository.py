from datetime import datetime, timezone
from hashlib import sha256
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeChunkRecord, KnowledgeSource
from app.schemas.knowledge import KnowledgeChunk, KnowledgePreviewResponse
from app.services.knowledge_ingestion import ingest_upload
from fastapi import UploadFile


def _source_response(source: KnowledgeSource, include_chunks: bool = False) -> dict:
    result = {
        "source_id": source.id,
        "tenant_id": source.tenant_id,
        "source_name": source.source_name,
        "source_type": source.source_type,
        "source_sha256": source.source_sha256,
        "version": source.version,
        "extracted_characters": source.extracted_characters,
        "chunk_count": len(source.chunks),
        "status": source.status,
        "uploaded_at": source.uploaded_at,
    }
    if include_chunks:
        result["chunks"] = [
            {
                "chunk_id": chunk.id,
                "source_id": source.id,
                "source_name": source.source_name,
                "source_type": source.source_type,
                "source_sha256": source.source_sha256,
                "chunk_index": chunk.chunk_index,
                "text": chunk.text,
                "char_start": chunk.char_start,
                "char_end": chunk.char_end,
            }
            for chunk in source.chunks
        ]
    return result


async def create_source(db: Session, tenant_id: str, upload: UploadFile) -> dict:
    tenant_id = tenant_id.strip()
    if not tenant_id or len(tenant_id) > 128:
        raise HTTPException(status_code=422, detail="tenant_id must contain 1 to 128 characters.")

    preview = await ingest_upload(upload)
    existing = db.scalar(select(KnowledgeSource).where(
        KnowledgeSource.tenant_id == tenant_id,
        KnowledgeSource.source_sha256 == preview.source_sha256,
    ))
    if existing and existing.status != "deleted":
        return _source_response(existing, include_chunks=True)
    if existing and existing.status == "deleted":
        existing.status = "active"
        existing.deleted_at = None
        db.commit()
        db.refresh(existing)
        return _source_response(existing, include_chunks=True)

    latest_version = db.scalar(select(func.max(KnowledgeSource.version)).where(
        KnowledgeSource.tenant_id == tenant_id,
        func.lower(KnowledgeSource.source_name) == preview.source_name.lower(),
    )) or 0

    source = KnowledgeSource(
        id=preview.source_id,
        tenant_id=tenant_id,
        source_name=preview.source_name,
        source_type=preview.source_type,
        source_sha256=preview.source_sha256,
        version=latest_version + 1,
        extracted_characters=preview.extracted_characters,
        status="active",
        uploaded_at=preview.uploaded_at,
    )
    source.chunks = [
        KnowledgeChunkRecord(
            id=sha256(f"{tenant_id}:{chunk.chunk_id}".encode()).hexdigest(),
            tenant_id=tenant_id,
            chunk_index=chunk.chunk_index,
            text=chunk.text,
            char_start=chunk.char_start,
            char_end=chunk.char_end,
        )
        for chunk in preview.chunks
    ]
    db.add(source)
    db.commit()
    db.refresh(source)
    return _source_response(source, include_chunks=True)


def list_sources(db: Session, tenant_id: str) -> list[dict]:
    if not tenant_id or len(tenant_id) > 128:
        raise HTTPException(status_code=422, detail="A valid tenant_id is required.")
    sources = db.scalars(
        select(KnowledgeSource)
        .where(KnowledgeSource.tenant_id == tenant_id, KnowledgeSource.status == "active")
        .order_by(KnowledgeSource.source_name, KnowledgeSource.version.desc())
    ).all()
    return [_source_response(source) for source in sources]


def get_source(db: Session, tenant_id: str, source_id: str) -> dict:
    source = db.scalar(select(KnowledgeSource).where(
        KnowledgeSource.id == source_id,
        KnowledgeSource.tenant_id == tenant_id,
        KnowledgeSource.status == "active",
    ))
    if not source:
        raise HTTPException(status_code=404, detail="Knowledge source not found.")
    return _source_response(source, include_chunks=True)


def soft_delete_source(db: Session, tenant_id: str, source_id: str) -> dict:
    source = db.scalar(select(KnowledgeSource).where(
        KnowledgeSource.id == source_id,
        KnowledgeSource.tenant_id == tenant_id,
        KnowledgeSource.status == "active",
    ))
    if not source:
        raise HTTPException(status_code=404, detail="Knowledge source not found.")
    source.status = "deleted"
    source.deleted_at = datetime.now(timezone.utc)
    db.commit()
    return {"source_id": source.id, "status": source.status, "deleted_at": source.deleted_at}
