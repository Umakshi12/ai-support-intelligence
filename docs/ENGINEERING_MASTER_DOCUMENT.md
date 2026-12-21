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

## Current implementation status: v0.1.0 foundation
### Implemented in repository
- FastAPI application and health endpoint.
- Pydantic ticket request/response schemas.
- Ticket validation endpoint.
- In-memory ticket create and retrieve endpoints.
- Seven backend tests in the starter package.
- GitHub Actions workflow for backend tests.
- Synthetic dataset generator targeting 1,000 records.
- Product requirements, architecture, evaluation and decision documentation.
- README and setup instructions.

### Not implemented yet
- Knowledge document upload and parsing.
- Chunking, embeddings, vector retrieval or reranking.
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
2. Knowledge ingestion: parsing PDF/DOCX/TXT, chunking, metadata, source/version tracking.
3. Retrieval baseline: local embeddings, pgvector, top-k retrieval and evaluation.
4. Grounded drafting: model adapter, source citations, abstention and escalation.
5. Human review: approve/edit/reject, audit trail and backend send gate.
6. Evaluation: classification, retrieval, answer quality, faithfulness, escalation, latency and cost.
7. Hardening: durable persistence, auth/RBAC, tenant isolation, observability and deployment.

## Engineering rules
- One milestone at a time; update code, tests and this document together.
- Run automated tests before declaring a milestone complete.
- Record the commit SHA and test result for each milestone.
- Never invent metrics, production usage, deployments or customer outcomes.
- Clearly label synthetic benchmark results as synthetic.
- Do not commit credentials, real customer information, local caches or virtual environments.
- No customer-facing response may be sent without a server-verified human approval record.

## Initial validation record
- Previous local starter-package test run: 7 passed.
- GitHub Actions workflow is committed. The initial repository push has not yet produced a visible workflow run in the connector check; CI status must be verified in GitHub Actions.
- The benchmark generator produces deterministic data from seed 42. The split is deterministic but not stratified, and the template data requires diversity and human review before use as a serious benchmark.

## Next task
Implement the knowledge ingestion engine as a separate, testable backend module. Start with safe local PDF, DOCX and TXT parsing, file validation, metadata extraction and chunking. Do not add embeddings until parsing/chunking tests pass.
