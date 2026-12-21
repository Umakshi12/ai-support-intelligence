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

## Current implementation status: v0.2.0
### Implemented in repository
- FastAPI application and health endpoint.
- Pydantic ticket request/response schemas.
- Ticket validation endpoint.
- In-memory ticket create and retrieve endpoints.
- PDF, DOCX and UTF-8 TXT upload parsing preview.
- Upload extension/signature checks and 10 MiB limit.
- DOCX archive entry-count and expanded-size checks.
- SHA-256 source fingerprint, source ID, timestamp and chunk metadata.
- Deterministic character chunking with overlap and source offsets.
- Knowledge preview API route.
- Tests for TXT, DOCX, invalid inputs and chunking.
- GitHub Actions workflow, synthetic dataset generator and engineering docs.

### Not implemented yet
- Durable knowledge source/chunk storage or document version lifecycle.
- OCR for scanned/image-only PDFs.
- Chunk embeddings, vector retrieval or reranking.
- LLM response generation or model evaluation.
- Citation/faithfulness quality gate.
- Approve/edit/reject UI and server-enforced send workflow.
- PostgreSQL persistence, authentication, RBAC or tenant isolation.
- Frontend dashboard, deployment or production observability.

## Architecture direction
- Frontend: Next.js + TypeScript reviewer workspace.
- Backend: FastAPI modular monolith.
- Database: PostgreSQL.
- Vector search: pgvector.
- Embeddings and LLM: configurable local/open-source-first models.
- Background jobs: Redis only when asynchronous workloads justify it.

## Milestone sequence
1. Foundation: completed in v0.1.0.
2. Knowledge ingestion: v0.2.0 preview parser and chunker implemented; persistence/version lifecycle remains.
3. Retrieval baseline: local embeddings, pgvector, top-k retrieval and evaluation.
4. Grounded drafting: model adapter, source citations, abstention and escalation.
5. Human review: approve/edit/reject, audit trail and backend send gate.
6. Evaluation: classification, retrieval, answer quality, faithfulness, escalation, latency and cost.
7. Hardening: durable persistence, auth/RBAC, tenant isolation, observability and deployment.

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
- New knowledge-ingestion tests are committed; the GitHub connector does not execute the test suite. Run CI or the documented local command before claiming a passing result.
- GitHub Actions workflow exists, but a successful run has not yet been verified.
- The benchmark generator uses seed 42; its split is deterministic but not stratified, and templates require human review before use as a serious benchmark.

## Next task
Implement persistence and lifecycle for knowledge sources/chunks, including document versioning, tenant-aware data model design and safe replacement/deletion semantics. Then add embeddings and retrieval only after persistence tests pass.
