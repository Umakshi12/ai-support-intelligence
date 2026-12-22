import math
import os
import re
from collections import Counter
from hashlib import sha256

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import KnowledgeChunkRecord, KnowledgeSource
from app.models.retrieval import KnowledgeEmbedding

DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"
TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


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


def _tokens(text: str) -> list[str]:
    return TOKEN_PATTERN.findall(text.lower())


def _rank_lexical(query: str, documents: list[dict]) -> list[dict]:
    """Small-corpus BM25 ranker; intentionally dependency-free."""
    if not documents:
        return []
    query_terms = _tokens(query)
    tokenized = [_tokens(doc["text"]) for doc in documents]
    document_frequency = Counter()
    for tokens in tokenized:
        document_frequency.update(set(tokens))
    average_length = sum(map(len, tokenized)) / len(tokenized) or 1.0
    total = len(documents)
    k1, b = 1.5, 0.75
    ranked = []
    for document, tokens in zip(documents, tokenized):
        frequencies = Counter(tokens)
        score = 0.0
        for term in query_terms:
            frequency = frequencies[term]
            if not frequency:
                continue
            df = document_frequency[term]
            inverse_frequency = math.log(1 + (total - df + 0.5) / (df + 0.5))
            denominator = frequency + k1 * (1 - b + b * len(tokens) / average_length)
            score += inverse_frequency * (frequency * (k1 + 1)) / denominator
        ranked.append({**document, "lexical_score": round(score, 6)})
    return sorted(ranked, key=lambda item: (-item["lexical_score"], item["chunk_id"]))


def _rank_semantic(query_vector: list[float], documents: list[dict]) -> list[dict]:
    ranked = []
    for document in documents:
        score = _cosine_similarity(query_vector, document["vector"])
        ranked.append({**document, "semantic_score": round(score, 6)})
    return sorted(ranked, key=lambda item: (-item["semantic_score"], item["chunk_id"]))


def _rrf_fuse(rankings: list[list[dict]], rrf_k: int = 60) -> list[dict]:
    """Reciprocal-rank fusion; rank lists may contain different candidate sets."""
    merged = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            key = item["chunk_id"]
            if key not in merged:
                merged[key] = dict(item)
                merged[key]["retrieval_score"] = 0.0
            merged[key]["retrieval_score"] += 1.0 / (rrf_k + rank)
    return sorted(
        merged.values(),
        key=lambda item: (-item["retrieval_score"], item["chunk_id"]),
    )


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


def search_knowledge(
    db: Session,
    tenant_id: str,
    query: str,
    top_k: int = 5,
    strategy: str = "hybrid",
) -> dict:
    tenant_id = tenant_id.strip()
    query = query.strip()
    if not tenant_id or len(tenant_id) > 128:
        raise HTTPException(status_code=422, detail="A valid tenant_id is required.")
    if not query or len(query) > 2000:
        raise HTTPException(status_code=422, detail="query must contain 1 to 2000 characters.")
    if top_k < 1 or top_k > 20:
        raise HTTPException(status_code=422, detail="top_k must be between 1 and 20.")
    if strategy not in {"semantic", "lexical", "hybrid"}:
        raise HTTPException(status_code=422, detail="strategy must be semantic, lexical, or hybrid.")

    model_name = configured_model_name()
    rows = db.execute(
        select(KnowledgeChunkRecord, KnowledgeSource)
        .join(KnowledgeSource, KnowledgeSource.id == KnowledgeChunkRecord.source_id)
        .where(
            KnowledgeChunkRecord.tenant_id == tenant_id,
            KnowledgeSource.tenant_id == tenant_id,
            KnowledgeSource.status == "active",
        )
        .order_by(KnowledgeChunkRecord.source_id, KnowledgeChunkRecord.chunk_index)
    ).all()
    documents = [{
        "chunk_id": chunk.id,
        "source_id": source.id,
        "source_name": source.source_name,
        "chunk_index": chunk.chunk_index,
        "char_start": chunk.char_start,
        "char_end": chunk.char_end,
        "text": chunk.text,
    } for chunk, source in rows]
    if not documents:
        return {"tenant_id": tenant_id, "model_name": model_name, "query": query, "strategy": strategy, "results": []}

    lexical_ranked = _rank_lexical(query, documents) if strategy in {"lexical", "hybrid"} else []
    if strategy == "lexical":
        ranked = lexical_ranked
        for item in ranked:
            item["score"] = item["lexical_score"]
    else:
        embeddings = db.execute(
            select(KnowledgeEmbedding).where(
                KnowledgeEmbedding.tenant_id == tenant_id,
                KnowledgeEmbedding.model_name == model_name,
            )
        ).scalars().all()
        embedding_by_chunk = {item.chunk_id: item for item in embeddings}
        semantic_documents = [
            {**document, "vector": embedding_by_chunk[document["chunk_id"]].vector}
            for document in documents if document["chunk_id"] in embedding_by_chunk
        ]
        if not semantic_documents:
            raise HTTPException(
                status_code=409,
                detail="No embeddings found for this tenant. Run POST /api/v1/knowledge/index first.",
            )
        model = get_embedding_model()
        query_vector = _as_vector(next(iter(model.query_embed(query))))
        semantic_ranked = _rank_semantic(query_vector, semantic_documents)
        if strategy == "semantic":
            ranked = semantic_ranked
            for item in ranked:
                item["score"] = item["semantic_score"]
        else:
            ranked = _rrf_fuse([lexical_ranked, semantic_ranked])
            for item in ranked:
                item["score"] = round(item["retrieval_score"], 8)

    results = []
    for item in ranked[:top_k]:
        results.append({
            key: value for key, value in item.items()
            if key in {
                "chunk_id", "source_id", "source_name", "chunk_index", "char_start", "char_end", "text",
                "score", "semantic_score", "lexical_score", "retrieval_score",
            }
        })
    return {
        "tenant_id": tenant_id,
        "model_name": model_name,
        "query": query,
        "strategy": strategy,
        "results": results,
    }
