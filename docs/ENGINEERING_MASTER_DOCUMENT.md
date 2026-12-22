# Engineering Master Document

## Project identity
- Name: AI Support Intelligence & Resolution System
- Repository: https://github.com/Umakshi12/ai-support-intelligence
- Target customer: SaaS support organization
- Benchmark target: 1,000 synthetic support tickets
- Response policy: human approval before customer-facing sending
- Cost principle: free/open-source first

## Product objective
Build an AI-assisted support operations system that accepts tickets, classifies requests, retrieves evidence from approved knowledge, drafts a response with traceable citations, evaluates quality, and routes drafts through a mandatory human review gate.

## Current implementation status: v0.4.0
### Implemented in repository
- FastAPI application, health endpoint and ticket validation/in-memory ticket endpoints.
- PDF, DOCX and UTF-8 TXT parsing with extension/signature checks and a 10 MiB upload limit.
- SHA-256 source fingerprint, deterministic chunk metadata and SQLAlchemy source/chunk persistence.
- SQLite default database; PostgreSQL connection URL support through psycopg.
- Tenant-scoped source list/get/delete queries, idempotency, versioning, soft deletion and reactivation.
- Local embedding adapter using FastEmbed with default model BAAI/bge-small-en-v1.5.
- Embedding vectors and model metadata persisted in a SQLAlchemy JSON column.
- Explicit tenant indexing endpoint and tenant-filtered top-K cosine similarity search endpoint.
- Configurable top-K constrained to 1–20.
- Synthetic labelled retrieval fixture and Precision@K, Recall@K and MRR evaluation script.
- Retrieval tests use a deterministic fake embedder to avoid network downloads in CI.
- README, architecture, project log and changelog updated.

### Not implemented yet
- Authentication and authorization; tenant_id is caller-supplied and is not a security boundary.
- Alembic migrations, backups, retention policy or production database hardening.
- OCR for scanned/image-only PDFs.
- pgvector, approximate nearest-neighbour indexing, hybrid retrieval or reranking.
- Larger independently reviewed retrieval benchmark and relevance judgments.
- LLM response generation, citations/faithfulness quality gate or model evaluation.
- Approve/edit/reject UI and server-enforced send workflow.
- PostgreSQL tenant row-level security, frontend, deployment or production observability.

## Architecture direction
- Frontend: Next.js + TypeScript reviewer workspace.
- Backend: FastAPI modular monolith.
- Persistence: SQLAlchemy with SQLite locally and PostgreSQL as intended shared database.
- Current retrieval: FastEmbed local CPU embeddings, JSON vector persistence and exact cosine scoring in application memory.
- Next retrieval step: pgvector, hybrid lexical/semantic search and optional reranking after a stronger evaluation set exists.
- LLM: configurable local/open-source-first model, introduced only after retrieval quality is measured.
- Background jobs: Redis only when asynchronous workloads justify it.

## Milestone sequence
1. Foundation: completed in v0.1.0.
2. Knowledge ingestion: parser and chunker completed in v0.2.0.
3. Knowledge persistence: source/chunk records, tenant partition key, versioning, idempotency and soft-delete lifecycle implemented in v0.3.0.
4. Retrieval foundation: local embeddings, persisted vectors, tenant-filtered top-K cosine retrieval and synthetic evaluation fixture implemented in v0.4.0.
5. Retrieval quality: pgvector, hybrid retrieval, reranking and reviewed benchmark.
6. Grounded drafting: model adapter, source citations, abstention and escalation.
7. Human review: approve/edit/reject, audit trail and backend send gate.
8. Evaluation and hardening: answer quality, faithfulness, escalation, latency, cost, auth/RBAC, tenant isolation, observability and deployment.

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
- v0.2.0 and v0.3.0 code and tests are committed; successful execution for those revisions was not independently verified at the time.
- v0.4.0 retrieval tests use a deterministic fake model; GitHub Actions must be checked before reporting CI status.
- The optional retrieval evaluator downloads and uses the actual local embedding model; its metrics are not yet recorded here.
- The ticket generator uses seed 42; its split is deterministic but not stratified, and templates require human review before use as a serious benchmark.

## Next task
Improve retrieval evaluation with a larger reviewed relevance dataset, then compare exact semantic retrieval with hybrid lexical/semantic retrieval and pgvector. Do not add answer generation until retrieval behavior is measurable.
