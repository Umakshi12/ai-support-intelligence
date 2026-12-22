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
### Implemented
- FastAPI application, health endpoint and ticket validation/in-memory ticket endpoints.
- PDF, DOCX and UTF-8 TXT parsing with extension/signature checks and a 10 MiB upload limit.
- SHA-256 source fingerprint, deterministic chunk metadata and SQLAlchemy source/chunk persistence.
- SQLite default database; PostgreSQL connection URL support through psycopg.
- Tenant-scoped source list/get/delete queries, idempotency, versioning, soft deletion and reactivation.
- Local embedding adapter using FastEmbed with default model `BAAI/bge-small-en-v1.5`.
- Embedding vectors and model metadata persisted in a SQLAlchemy JSON column.
- Tenant-filtered top-K semantic cosine retrieval.
- Dependency-free BM25 lexical ranking over active tenant chunks.
- Hybrid ranking using reciprocal-rank fusion (RRF) of BM25 and semantic candidate lists.
- Search API supports semantic, lexical and hybrid strategies; hybrid remains the default.
- Expanded 20-query hand-labelled synthetic benchmark with adversarial near-miss negatives, one multi-relevant query and one unanswerable query.
- Evaluation script compares Precision@3, Recall@3, MRR@3 and HitRate@3, including per-query top-K IDs and answerability counts.
- Deterministic fake-embedder tests for regular CI.
- Manual GitHub Actions workflow for real-model retrieval evaluation.
- Checked-in benchmark summary at `reports/retrieval-evaluation-2026-12-22.md`.

### Not implemented
- Authentication and authorization; caller-supplied `tenant_id` is not a security boundary.
- Alembic migrations, backups, retention policy or production database hardening.
- OCR for scanned/image-only PDFs.
- pgvector, approximate nearest-neighbour indexing or database-side vector search.
- Learned reranking and an independently adjudicated relevance dataset.
- LLM response generation, chunk-level answer citations, faithfulness quality gate or calibrated abstention.
- Approve/edit/reject UI and server-enforced send workflow.
- PostgreSQL tenant row-level security, frontend, deployment or production observability.

## Real-model retrieval benchmark (2026-12-22)
- GitHub Actions run: [51015014022](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51015014022), completed successfully.
- Artifact ID: `17528682304`; artifact name: `retrieval-evaluation-cc33cc6a55ff3f453b859ce36a1268b5e00f4ef0`.
- Model: configured FastEmbed default, `BAAI/bge-small-en-v1.5`.
- Fixture: 20 synthetic queries, 19 answerable and 1 unanswerable; K=3.

| Strategy | Precision@3 | Recall@3 | MRR@3 | HitRate@3 |
|---|---:|---:|---:|---:|
| Semantic | 0.3333 | 0.9500 | **0.9500** | 0.9500 |
| BM25 lexical | 0.2833 | 0.8000 | 0.7167 | 0.8000 |
| Hybrid RRF | 0.3333 | 0.9500 | 0.8167 | 0.9500 |

Interpretation:
- Semantic retrieval achieved the highest MRR@3 in this fixture.
- Semantic and hybrid tied on Recall@3 and HitRate@3; hybrid had lower MRR@3 and did not improve the aggregate retrieval metrics here.
- BM25 was lower on all four aggregate metrics for this fixture, but remains useful to retain as a comparison and possible exact-term fallback.
- Do not change the API default based on this small test set alone.
- The unanswerable query still received three candidates from every strategy; there is no abstention behavior yet.

Limitations:
- Only 20 hand-authored synthetic queries; relevance labels have not been independently adjudicated.
- Synthetic fixture results are regression evidence only, not production quality claims.
- One unanswerable case cannot validate a no-answer classifier or confidence threshold.
- No latency, throughput, cost, faithfulness or representative-corpus measurements were collected.
- Regular CI uses a deterministic fake embedder; the recorded benchmark used the actual configured local model.

Full interpretation and run metadata: [reports/retrieval-evaluation-2026-12-22.md](../reports/retrieval-evaluation-2026-12-22.md).

## Architecture direction
- Frontend: Next.js + TypeScript reviewer workspace.
- Backend: FastAPI modular monolith.
- Persistence: SQLAlchemy with SQLite locally and PostgreSQL as intended shared database.
- Current retrieval: FastEmbed local CPU embeddings, JSON vector persistence, exact cosine scoring, BM25 and RRF.
- Vector DB decision: retain the portable exact-search baseline until representative corpus-size and latency measurements justify pgvector.
- LLM: configurable local/open-source-first model, introduced only after retrieval diagnostics and evidence quality are reviewed.
- Background jobs: Redis only when asynchronous workloads justify it.

## Milestone sequence
1. Foundation: completed in v0.1.0.
2. Knowledge ingestion: completed in v0.2.0.
3. Knowledge persistence: completed in v0.3.0.
4. Retrieval foundation: completed in v0.4.0.
5. Retrieval quality baseline: completed in v0.5.0.
6. Retrieval evaluation hardening and real-model baseline: completed in v0.6.0.
7. Grounded drafting: next; model adapter, chunk-level citations, structured output, abstention and escalation.
8. Human review: approve/edit/reject, audit trail and backend send gate.
9. Evaluation and hardening: answer quality, faithfulness, escalation, latency, cost, auth/RBAC, tenant isolation, observability and deployment.

## Engineering rules
- One milestone at a time; update code, tests and this document together.
- Update README.md whenever implementation, setup, API or limitations change.
- Run automated tests before declaring a milestone complete.
- Record commit SHA and test result for each milestone.
- Never invent metrics, production usage, deployments or customer outcomes.
- Clearly label synthetic benchmark results as synthetic.
- Do not commit credentials, real customer information, local caches or virtual environments.
- No customer-facing response may be sent without a server-verified human approval record.

## Validation record
- v0.4.0 GitHub Actions run 51002496572 completed successfully, including dependency installation and tests.
- v0.5.0 code and tests passed in GitHub Actions run 51012410255 on commit 48024c2a6b3dcd12b187b80fac05ac59030a7b5d.
- v0.6.0 retrieval evaluation hardening tests passed in GitHub Actions run 51013675776.
- Real-model benchmark workflow run 51015014022 completed successfully; see the recorded metrics above.
- Ticket generator uses seed 42; its split is deterministic but not stratified, and templates require review before serious use.

## Next task: Milestone 7 - grounded answer drafting
Before implementation, improve benchmark diagnostics and review the synthetic relevance judgments. Then build a provider abstraction for a local/open-source-first generation model. The draft contract should include answer text, exact source/chunk citations, evidence status, escalation reason and review status. The system must abstain when retrieved evidence is insufficient and must never send a customer-facing response without a server-verified human approval record. Evaluate citation correctness and unsupported-claim behavior with tests before adding any sending integration.
