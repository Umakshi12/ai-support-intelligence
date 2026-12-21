# Engineering Project Log

## Project configuration
- Product: AI Support Intelligence & Resolution System
- Customer scenario: SaaS company
- Benchmark target: 1,000 synthetic tickets
- Response policy: human approval before sending
- Cost policy: free/open-source first

## Milestone 1: Foundation
Status: Implemented in the starter package. Automated tests passed in the local build environment (7 tests). Re-run in your development environment and CI.
Deliverables: FastAPI foundation, ticket validation and local storage, tests, dataset generator, documentation.

## Milestone 2: Knowledge ingestion preview
Status: Implemented in repository; test execution not yet independently verified.
Deliverables: PDF, DOCX and UTF-8 TXT parsing; upload validation; source fingerprints; deterministic chunks; preview endpoint.
Limitations: No OCR and no persistence in that revision.

## Milestone 3: Knowledge persistence and lifecycle
Status: Implemented in repository; test execution not yet independently verified.
Deliverables:
- SQLAlchemy source and chunk records.
- SQLite local default and PostgreSQL connection URL support.
- Tenant-scoped source list/read/delete operations.
- Idempotent same-content upload within a tenant.
- Incrementing version number when changed content reuses a filename.
- Soft deletion and same-content reactivation.
- Tenant-scoped chunk IDs.
- New lifecycle tests and updated README.
Limitations:
- Caller-supplied tenant_id is not authentication or authorization.
- No schema migration tool, OCR, embeddings, vector search or LLM.
- Ticket records remain in-memory.

## Engineering log template
For every milestone, record date, commit, problem, hypothesis, implementation, test command/result, baseline, experiment, measured result, trade-offs, known limitations and next action.

## Metric integrity
Only measured values from recorded test runs may be presented as achievements on a CV. Synthetic benchmark results must be identified as synthetic.
