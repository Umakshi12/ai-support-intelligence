# Architecture

## Current implementation
A modular FastAPI application with Pydantic schemas, SQLAlchemy persistence for knowledge sources/chunks, and a temporary in-memory ticket repository.

## Target architecture
- Next.js + TypeScript: ticket inbox, ticket detail, reviewer workspace and analytics.
- FastAPI: API boundary, validation, workflow orchestration and domain services.
- PostgreSQL: durable tickets, users, documents, review decisions and audit events.
- pgvector: document embeddings and similarity search.
- Local embedding model: minimize recurring API cost.
- Configurable local LLM: response generation experiments; model must be replaceable.
- Redis: background ingestion and evaluation jobs when needed.

## Knowledge ingestion and lifecycle
1. Upload PDF, DOCX or UTF-8 TXT.
2. Validate extension, signature and size; parse in memory.
3. Normalize text and split into deterministic overlapping chunks.
4. Fingerprint original bytes with SHA-256.
5. Persist a source record and chunk rows in one SQLAlchemy transaction.
6. Deduplicate identical content per tenant; increment version for changed content under the same filename.
7. Soft-delete sources so normal retrieval can exclude them while preserving lifecycle history.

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
3. PostgreSQL + pgvector: one primary data platform for relational and vector data.
4. Human approval by default: safer and aligned with product requirements.
5. Local-first model experiments: control cost and avoid provider lock-in.
6. Keep tenant identity out of caller trust until authentication and authorization are implemented.
