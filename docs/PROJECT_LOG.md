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
Status: Implemented in repository; test execution was not independently verified at milestone completion.
Deliverables: PDF, DOCX and UTF-8 TXT parsing; upload validation; source fingerprints; deterministic chunks; preview endpoint.
Limitations: No OCR and no persistence in that revision.

## Milestone 3: Knowledge persistence and lifecycle
Status: Implemented in repository; test execution was not independently verified at milestone completion.
Deliverables: SQLAlchemy source/chunk records; SQLite default and PostgreSQL URL support; tenant-scoped source operations; idempotency; versioning; soft deletion/reactivation; lifecycle tests.
Limitations: Caller-supplied tenant_id is not authentication or authorization. No migrations, OCR, embeddings or vector search in that revision.

## Milestone 4: Retrieval foundation (v0.4.0)
Status: Code and tests committed; CI/test outcome must be confirmed before marking validation successful.
Deliverables:
- FastEmbed local embedding adapter; default model BAAI/bge-small-en-v1.5.
- Embedding vectors and model metadata persisted as JSON records.
- Explicit tenant indexing endpoint; repeated indexing skips existing chunk/model pairs.
- Tenant-filtered top-K exact cosine similarity search endpoint.
- Synthetic labelled evaluation fixture and Precision@K, Recall@K and MRR script.
- Deterministic fake embedding model in tests to avoid model downloads in CI.
Trade-offs:
- Portable JSON vector storage avoids a pgvector dependency for the first baseline.
- Search currently loads tenant vectors into application memory and computes exact cosine scores; this is not suitable for large corpora without further indexing.
- First actual model use requires downloading model artifacts.
- The four-query evaluation fixture is a smoke test only and must not be represented as production retrieval quality.
- Tenant ID remains caller supplied and is not a security boundary.

## Engineering log template
For every milestone, record date, commit, problem, hypothesis, implementation, test command/result, baseline, experiment, measured result, trade-offs, known limitations and next action.

## Metric integrity
Only measured values from recorded test runs may be presented as achievements on a CV. Synthetic benchmark results must be identified as synthetic.
