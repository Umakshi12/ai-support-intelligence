# Architecture

## Current implementation
A modular FastAPI application with Pydantic schemas, SQLAlchemy persistence for knowledge sources, chunks and embedding vectors, and a temporary in-memory ticket repository.

## Target architecture
- Next.js + TypeScript: ticket inbox, ticket detail, reviewer workspace and analytics.
- FastAPI: API boundary, validation, workflow orchestration and domain services.
- PostgreSQL: durable tickets, users, documents, review decisions and audit events.
- pgvector: planned vector search backend; not implemented in v0.4.0.
- FastEmbed local model: CPU-friendly embeddings to minimize recurring API cost.
- Configurable local LLM: response generation experiments only after retrieval quality is evaluated.
- Redis: background ingestion and evaluation jobs when needed.

## Knowledge ingestion and lifecycle
1. Upload PDF, DOCX or UTF-8 TXT.
2. Validate extension, signature and size; parse in memory.
3. Normalize text and split into deterministic overlapping chunks.
4. Fingerprint original bytes with SHA-256.
5. Persist a source record and chunk rows in one SQLAlchemy transaction.
6. Deduplicate identical content per tenant; increment version for changed content under the same filename.
7. Soft-delete sources so normal retrieval excludes them while preserving lifecycle history.

## Retrieval flow (v0.4.0)
1. Client calls the tenant indexing endpoint after ingestion.
2. FastEmbed loads the configured model lazily; default is `BAAI/bge-small-en-v1.5`.
3. Each active chunk receives a vector record containing tenant, model name, dimensions and JSON vector.
4. Indexing is idempotent for an existing chunk/model pair.
5. Search embeds the query using the same model.
6. Backend loads only the requested tenant's active-source vectors, computes exact cosine similarity, sorts deterministically and returns top-K evidence chunks.
7. Evaluation script scores a small labelled synthetic corpus using Precision@K, Recall@K and MRR.

## Request flow
Ticket intake -> validation -> classification -> retrieval -> grounded draft -> quality gate -> human review -> approved response record.

## Trust boundaries
- Customer text and uploaded documents are untrusted input.
- Retrieved text is evidence, not executable instruction.
- Model output is untrusted until validated and reviewed.
- The backend must reject any send action without a valid approval record.
- Current tenant_id request parameters are development-only partition keys. A verified authenticated principal must supply tenant identity before multi-user exposure.

## Decisions
1. Modular monolith first: lower operational overhead while boundaries remain explicit.
2. SQLAlchemy with SQLite locally and PostgreSQL as the intended shared relational store.
3. Local embedding model via FastEmbed: no per-request embedding API bill; first model load requires model download access.
4. JSON vector storage and exact cosine scoring are a portable baseline, not a scalable vector database. pgvector is deferred until measured retrieval needs justify it.
5. Human approval by default: safer and aligned with product requirements.
6. Keep tenant identity out of caller trust until authentication and authorization are implemented.
