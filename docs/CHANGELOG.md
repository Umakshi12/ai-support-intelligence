# Changelog

## 0.4.0 - Retrieval foundation
- Added FastEmbed local embedding integration with a configurable model and BAAI/bge-small-en-v1.5 default.
- Added SQLAlchemy embedding records with tenant, model and vector metadata.
- Added explicit tenant indexing and top-K semantic search API endpoints.
- Added exact cosine similarity scoring over active knowledge sources.
- Added a small synthetic labelled retrieval fixture and Precision@K, Recall@K and MRR evaluator.
- Added deterministic fake-embedder tests so CI does not download model files.
- Updated README, architecture and engineering records.

Known limitations:
- Caller-supplied tenant_id is not authentication or authorization.
- Embedding vectors use JSON storage and exact in-memory scoring; pgvector and approximate search are not implemented.
- First real embedding run downloads model artifacts.
- Evaluation fixture is intentionally small and synthetic; no production quality claims.
- No OCR, hybrid search, reranking, LLM generation, reviewer workflow or deployment.

## 0.3.0 - Knowledge persistence and lifecycle
- Added SQLAlchemy source and chunk models.
- Added SQLite local database default and PostgreSQL connection support.
- Added persistent source upload and tenant-scoped list/read operations.
- Added content-hash idempotency and filename-based version increments.
- Added soft deletion and reactivation for identical content.
- Scoped chunk identifiers by tenant.
- Added persistence lifecycle tests.
- Updated README, architecture and engineering records.

Known limitations:
- Tenant ID is supplied by the caller until authentication is implemented; it is not a security boundary.
- No Alembic migrations, retention policy, backups, OCR, embeddings or vector retrieval.
- Tests for that GitHub revision were not independently verified.
