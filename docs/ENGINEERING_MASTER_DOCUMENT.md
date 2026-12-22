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

## Current implementation status: v0.6.0
### Implemented in repository
- FastAPI application, health endpoint and ticket validation/in-memory ticket endpoints.
- PDF, DOCX and UTF-8 TXT parsing with extension/signature checks and a 10 MiB upload limit.
- SHA-256 source fingerprint, deterministic chunk metadata and SQLAlchemy source/chunk persistence.
- SQLite default database; PostgreSQL connection URL support through psycopg.
- Tenant-scoped source list/get/delete queries, idempotency, versioning, soft deletion and reactivation.
- Local embedding adapter using FastEmbed with default model BAAI/bge-small-en-v1.5.
- Embedding vectors and model metadata persisted in a SQLAlchemy JSON column.
- Tenant-filtered top-K semantic cosine retrieval.
- Dependency-free BM25 lexical ranking over active tenant chunks.
- Hybrid ranking using reciprocal-rank fusion (RRF) of BM25 and semantic candidate lists.
- Search API supports semantic, lexical and hybrid strategies; hybrid is default.
- Expanded 20-query hand-labelled synthetic benchmark with adversarial near-miss negatives, one multi-relevant query and one unanswerable query.
- Evaluation script compares Precision@3, Recall@3, MRR@3 and HitRate@3 for all three strategies, with per-query top-K IDs and answerable/unanswerable counts.
- Automated retrieval tests use a deterministic fake embedder to avoid model downloads in CI.
- README, architecture, project log and changelog updated.

### Not implemented yet
- Authentication and authorization; tenant_id is caller-supplied and is not a security boundary.
- Alembic migrations, backups, retention policy or production database hardening.
- OCR for scanned/image-only PDFs.
- pgvector, approximate nearest-neighbour indexing or database-side vector search.
- Learned reranking and an independently adjudicated relevance dataset; the current hard negatives are hand-authored synthetic cases.
- LLM response generation, citations/faithfulness quality gate or model evaluation.
- Approve/edit/reject UI and server-enforced send workflow.
- PostgreSQL tenant row-level security, frontend, deployment or production observability.

## Architecture direction
- Frontend: Next.js + TypeScript reviewer workspace.
- Backend: FastAPI modular monolith.
- Persistence: SQLAlchemy with SQLite locally and PostgreSQL as intended shared database.
- Current retrieval: FastEmbed local CPU embeddings, JSON vector persistence, exact cosine scoring, BM25 and RRF.
- Vector DB decision: retain the portable exact-search baseline for now. No representative corpus-size or latency evidence yet justifies introducing pgvector in this milestone.
- LLM: configurable local/open-source-first model, introduced only after retrieval quality is measured.
- Background jobs: Redis only when asynchronous workloads justify it.

## Milestone sequence
1. Foundation: completed in v0.1.0.
2. Knowledge ingestion: parser and chunker completed in v0.2.0.
3. Knowledge persistence: source/chunk records, tenant partition key, versioning, idempotency and soft-delete lifecycle implemented in v0.3.0.
4. Retrieval foundation: local embeddings, persisted vectors, tenant-filtered top-K cosine retrieval and synthetic evaluation fixture implemented in v0.4.0.
5. Retrieval quality baseline: BM25, semantic and RRF hybrid strategies plus expanded synthetic comparison benchmark implemented in v0.5.0.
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
- v0.4.0 GitHub Actions run 51002496572 completed successfully, including dependency installation and the test step.
- v0.5.0 code and retrieval tests passed in GitHub Actions run 51012410255 on commit 48024c2a6b3dcd12b187b80fac05ac59030a7b5d (dataset/evaluator revision). Documentation-only follow-up commits triggered separate workflow runs; their status is tracked independently.
- The optional comparison evaluator downloads and uses the actual local embedding model; no real-model benchmark metrics are recorded yet.
- The ticket generator uses seed 42; its split is deterministic but not stratified, and templates require human review before use as a serious benchmark.
- The 20-query retrieval fixture is hand-labelled synthetic data with near-miss negatives, a multi-relevant case and an unanswerable case. It is useful for regression checks but is too small and not independently adjudicated; it cannot support general quality claims. The evaluator reports ranking behavior, not abstention quality.

## Next task
Independently adjudicate and expand relevance judgments, run the 20-query semantic/BM25/hybrid evaluator with the real local embedding model, and record the generated JSON report. Then use representative corpus-size and latency measurements to decide whether pgvector is warranted. Only after that baseline is reviewed should grounded answer generation begin.
