# Engineering Master Document

## Project identity
- Name: AI Support Intelligence & Resolution System
- Repository: https://github.com/Umakshi12/ai-support-intelligence
- Target customer: SaaS support organization
- Benchmark target: 1,000 synthetic support tickets
- Response policy: human approval before customer-facing sending
- Cost principle: free/open-source first

## Product objective
Build an AI-assisted support operations system that accepts tickets, classifies requests, retrieves evidence from approved knowledge sources, drafts a response with traceable citations, evaluates quality, and routes drafts through a mandatory human review gate.

## Current implementation status: v0.3.0
### Implemented in repository
- FastAPI application and health endpoint.
- Pydantic ticket request/response schemas.
- Ticket validation endpoint and in-memory ticket create/read endpoints.
- PDF, DOCX and UTF-8 TXT parsing with extension/signature checks and a 10 MiB upload limit.
- DOCX archive entry-count and expanded-size checks.
- SHA-256 source fingerprint, source ID, upload timestamp and deterministic chunk metadata.
- SQLAlchemy knowledge source and chunk tables.
- SQLite default database; PostgreSQL URL support through psycopg.
- Tenant-scoped list/get/delete queries.
- Idempotent same-content uploads per tenant.
- Filename-based monotonically increasing document version numbers for changed content.
- Soft deletion and reactivation of identical content.
- Tenant-scoped chunk primary keys.
- API tests for persistence, idempotency, versioning, tenant isolation and lifecycle.
- README, project log, changelog and architecture docs updated.

### Not implemented yet
- Authentication and authorization; tenant_id is currently caller-supplied and is not a security boundary.
- Alembic migrations, backups, retention policy or production database hardening.
- OCR for scanned/image-only PDFs.
- Chunk embeddings, vector retrieval or reranking.
- LLM response generation or model evaluation.
- Citation/faithfulness quality gate.
- Approve/edit/reject UI and server-enforced send workflow.
- PostgreSQL tenant row-level security.
- Frontend dashboard, deployment or production observability.

## Architecture direction
- Frontend: Next.js + TypeScript reviewer workspace.
- Backend: FastAPI modular monolith.
- Persistence: SQLAlchemy models with SQLite for local development and PostgreSQL as the intended shared database.
- Vector search: pgvector after a retrieval baseline is designed.
- Embeddings and LLM: configurable local/open-source-first models.
- Background jobs: Redis only when asynchronous workloads justify it.

## Milestone sequence
1. Foundation: completed in v0.1.0.
2. Knowledge ingestion: parser and chunker completed in v0.2.0.
3. Knowledge persistence: source/chunk records, tenant partition key, versioning, idempotency and soft-delete lifecycle implemented in v0.3.0.
4. Retrieval baseline: local embeddings, pgvector, top-k retrieval and evaluation.
5. Grounded drafting: model adapter, source citations, abstention and escalation.
6. Human review: approve/edit/reject, audit trail and backend send gate.
7. Evaluation and hardening: answer quality, faithfulness, escalation, latency, cost, auth/RBAC, tenant isolation, observability and deployment.

## Engineering rules
- One milestone at a time; update code, tests and this document together.
- Update README.md whenever implementation, setup, API or limitations change.
- Run automated tests before declaring a milestone complete.
- Record the commit SHA and test result for each milestone.
- Never invent metrics, production usage, deployments or customer outcomes.
- Clearly label synthetic benchmark results as synthetic.
- Do not commit credentials, real customer information, local caches or virtual environments.
- No customer-facing response may be sent without a server-verified human approval record.

## Validation record
- Previous starter-package local test run: 7 passed.
- v0.2.0 and v0.3.0 code and tests are committed, but successful execution for these GitHub revisions has not yet been independently verified.
- GitHub Actions workflow exists; a successful run must be confirmed before claiming CI success.
- The benchmark generator uses seed 42; its split is deterministic but not stratified, and templates require human review before use as a serious benchmark.

## Next task
Build the retrieval baseline over persisted chunks. First choose and implement a reproducible local embedding model, persist embedding metadata and vectors, then evaluate top-k retrieval on a labeled synthetic query set before adding an LLM.
