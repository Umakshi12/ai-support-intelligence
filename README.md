# AI Support Intelligence & Resolution System

A production-minded AI support operations platform for SaaS teams. It is designed to ingest support tickets, retrieve evidence from approved company knowledge, prepare grounded response drafts, and require human approval before a response can be sent.

> **Current status: v0.3.0 knowledge persistence.** Implemented: FastAPI ticket intake/validation, PDF/DOCX/TXT parsing, durable knowledge source/chunk records via SQLAlchemy, tenant-scoped source queries, content fingerprints, document versions, idempotent uploads, soft deletion/reactivation, deterministic chunking and tests. Not yet implemented: authentication, embeddings, vector retrieval, RAG, model inference, reviewer UI or deployment.

## Principles
- Human approval is mandatory before any customer-facing response is sent.
- AI outputs must be traceable to retrieved evidence.
- Unknown or sensitive requests should be escalated, not guessed.
- Evaluation must be reproducible and honestly reported.
- Use synthetic data only; never commit real customer data or secrets.
- Uploaded files are parsed in memory; extracted text and chunks are persisted in the configured database.

## Repository layout
- `backend/`: FastAPI service, SQLAlchemy models and tests
- `data/`: synthetic benchmark data (generated locally)
- `docs/`: product, architecture, evaluation and decision records
- `scripts/`: deterministic dataset generator
- `frontend/`: planned Next.js reviewer workspace

## Quick start
Python 3.11+ recommended.

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

By default, SQLAlchemy uses a local SQLite file at `backend/knowledge.db`. This file is ignored by Git. To use PostgreSQL, set `DATABASE_URL` before starting the app, for example:

```bash
# Example only; use your own local credentials
export DATABASE_URL="postgresql+psycopg://user:password@localhost:5432/ai_support"
```

The application creates missing tables at startup for this development milestone. A versioned migration system (Alembic) is not added yet.

Open http://127.0.0.1:8000/docs

## Tests
```bash
cd backend
pytest -q
```

## Generate the benchmark
From the repository root:
```bash
python scripts/generate_dataset.py
```
The generator creates 1,000 fictional tickets and 700/150/150 train/validation/test splits with a fixed seed. The split is deterministic but not stratified. Templates are an initial scaffold and require human review before being treated as a serious benchmark.

## API

### Tickets
- `GET /health`: service health
- `POST /api/v1/tickets/validate`: validate a ticket payload without persisting it
- `POST /api/v1/tickets`: create an in-memory ticket record
- `GET /api/v1/tickets/{ticket_id}`: retrieve an in-memory record

### Knowledge
- `POST /api/v1/knowledge/preview`: parse a document without persisting it
- `POST /api/v1/knowledge/sources`: persist a PDF, DOCX or UTF-8 TXT source and its chunks
- `GET /api/v1/knowledge/sources?tenant_id=...`: list active sources for a tenant
- `GET /api/v1/knowledge/sources/{source_id}?tenant_id=...`: fetch a source and its chunks
- `DELETE /api/v1/knowledge/sources/{source_id}?tenant_id=...`: soft-delete a source

Upload uses multipart form fields `tenant_id` and `file`. The parser enforces the 10 MiB limit, checks supported extensions and file signatures, rejects encrypted PDFs, and bounds DOCX archive entry count and expanded size. Chunks are 1,000 characters with 150-character overlap and preserve character offsets.

### Source lifecycle
- Re-uploading identical content for the same tenant is idempotent and returns the existing source.
- Uploading changed content with the same filename creates the next version number.
- Deletion is soft: the source is hidden from normal list/get operations while its records remain available for a future retention policy.
- Re-uploading a previously soft-deleted identical document reactivates that source record.
- Chunk identifiers are tenant-scoped to prevent cross-tenant primary-key collisions.

**Security boundary warning:** authentication and authorization are not implemented yet. The current `tenant_id` form/query parameter is caller-supplied and is only a development partitioning mechanism. It is not proof of identity and must not be exposed to untrusted users or used for real customer data. A later auth milestone must derive tenant identity from a verified principal, not trust request parameters.

## Safety and limitations
The current API does not call an LLM or send messages to customers. The approval flag is represented in the ticket model; a full approve/edit/reject workflow and server-side send gate are future work. Scanned/image-only PDFs may return no text; OCR is not included. Database tables are created at startup, but schema migrations, backups, retention controls and production hardening are not included. No production performance claims are made.

## Milestones
1. Foundation: API, schemas, synthetic dataset generator, tests and docs.
2. Knowledge ingestion: parsing, validation, metadata and deterministic chunking.
3. Knowledge persistence: SQLAlchemy source/chunk tables, tenant partition key, versions, idempotency and soft-delete lifecycle.
4. Retrieval: local embeddings, pgvector, retrieval baseline and reranking.
5. Draft generation: grounded answers, citations, refusal and abstention.
6. Human review: approve/edit/reject, immutable audit events and send gate.
7. Evaluation and production hardening: measured quality, persistence migrations, auth/RBAC, observability and deployment.

## License
MIT. See [LICENSE](LICENSE).
