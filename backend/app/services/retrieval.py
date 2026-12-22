import math
import os
from hashlib import sha256

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeChunkRecord, KnowledgeSource
from app.models.retrieval import KnowledgeEmbedding

DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"


def configured_model_name() -> str:
    return os.getenv("EMBEDDING_MODEL", DEFAULT_MODEL)


def get_embedding_model():
    """Load a CPU-friendly, open model lazily; tests can replace this factory."""
    try:
        from fastembed import TextEmbedding
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail="Local embedding dependency is unavailable. Install backend requirements.",
        ) from exc
    try:
        return TextEmbedding(model_name=configured_model_name())
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Could not load embedding model '{configured_model_name()}'. "
                   "Check model download access and local cache.",
        ) from exc


def _as_vector(values) -> list[float]:
    if hasattr(values, "tolist"):
        values = values.tolist()
    vector = [float(value) for value in values]
    if not vector or not all(math.isfinite(value) for value in vector):
        raise ValueError("Embedding model returned an invalid vector.")
    return vector


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        raise ValueError("Embedding dimensions do not match.")
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return sum(a * b for a, b in zip(left, right)) / (left_norm * right_norm)


def index_knowledge(db: Session, tenant_id: str) -> dict:
    tenant_id = tenant_id.strip()
    if not tenant_id or len(tenant_id) > 128:
        raise HTTPException(status_code=422, detail="A valid tenant_id is required.")

    model_name = configured_model_name()
    rows = db.execute(
        select(KnowledgeChunkRecord)
        .join(KnowledgeSource, KnowledgeSource.id == KnowledgeChunkRecord.source_id)
        .where(
            KnowledgeChunkRecord.tenant_id == tenant_id,
            KnowledgeSource.status == "active",
        )
        .order_by(KnowledgeChunkRecord.source_id, KnowledgeChunkRecord.chunk_index)
    ).scalars().all()
    existing_ids = set(db.scalars(
        select(KnowledgeEmbedding.chunk_id).where(
            KnowledgeEmbedding.tenant_id == tenant_id,
            KnowledgeEmbedding.model_name == model_name,
        )
    ).all())
    pending = [chunk for chunk in rows if chunk.id not in existing_ids]
    if not pending:
        return {"tenant_id": tenant_id, "model_name": model_name, "indexed": 0, "already_indexed": len(rows)}

    model = get_embedding_model()
    try:
        vectors = list(model.embed([chunk.text for chunk in pending]))
        if len(vectors) != len(pending):
            raise ValueError("Embedding model returned an unexpected number of vectors.")
        records = []
        for chunk, raw_vector in zip(pending, vectors):
            vector = _as_vector(raw_vector)
            records.append(KnowledgeEmbedding(
                id=sha256(f"{chunk.id}:{model_name}".encode()).hexdigest(),
                chunk_id=chunk.id,
                tenant_id=tenant_id,
                model_name=model_name,
                dimensions=len(vector),
                vector=vector,
            ))
        db.add_all(records)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {
        "tenant_id": tenant_id,
        "model_name": model_name,
        "indexed": len(records),
        "already_indexed": len(rows) - len(pending),
    }


def search_knowledge(db: Session, tenant_id: str, query: str, top_k: int = 5) -> dict:
    tenant_id = tenant_id.strip()
    query = query.strip()
    if not tenant_id or len(tenant_id) > 128:
        raise HTTPException(status_code=422, detail="A valid tenant_id is required.")
    if not query or len(query) > 2000:
        raise HTTPException(status_code=422, detail="query must contain 1 to 2000 characters.")
    if top_k < 1 or top_k > 20:
        raise HTTPException(status_code=422, detail="top_k must be between 1 and 20.")

    model_name = configured_model_name()
    stored = db.execute(
        select(KnowledgeEmbedding, KnowledgeChunkRecord, KnowledgeSource)
        .join(KnowledgeChunkRecord, KnowledgeChunkRecord.id == KnowledgeEmbedding.chunk_id)
        .join(KnowledgeSource, KnowledgeSource.id == KnowledgeChunkRecord.source_id)
        .where(
            KnowledgeEmbedding.tenant_id == tenant_id,
            KnowledgeEmbedding.model_name == model_name,
            KnowledgeSource.tenant_id == tenant_id,
            KnowledgeSource.status == "active",
        )
    ).all()
    if not stored:
        return {"tenant_id": tenant_id, "model_name": model_name, "query": query, "results": []}

    model = get_embedding_model()
    query_vector = _as_vector(next(iter(model.query_embed(query))))
    ranked = []
    for embedding, chunk, source in stored:
        score = _cosine_similarity(query_vector, embedding.vector)
        ranked.append({
            "chunk_id": chunk.id,
            "source_id": source.id,
            "source_name": source.source_name,
            "chunk_index": chunk.chunk_index,
            "text": chunk.text,
            "score": round(score, 6),
        })
    ranked.sort(key=lambda item: (-item["score"], item["chunk_id"]))
    return {
        "tenant_id": tenant_id,
        "model_name": model_name,
        "query": query,
        "results": ranked[:top_k],
    }
