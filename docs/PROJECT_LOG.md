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
Status: GitHub Actions run 51002496572 completed successfully.
Deliverables: FastEmbed local embedding adapter; persisted JSON vectors; idempotent tenant indexing; tenant-filtered top-K cosine search; four-query synthetic smoke evaluator.
Limitations: Exact in-memory scoring, no pgvector, caller-supplied tenant ID is not a security boundary.

## Milestone 5: Retrieval quality baseline (v0.5.0)
Status: Code and tests committed. GitHub Actions run 51012410255 completed successfully on commit 48024c2a6b3dcd12b187b80fac05ac59030a7b5d, including dependency installation and pytest.
Deliverables:
- Dependency-free BM25 lexical ranking.
- Semantic ranking retained as a separate strategy.
- Hybrid reciprocal-rank fusion (RRF) with k=60.
- Search API accepts semantic, lexical or hybrid strategy; hybrid is default.
- Lexical search can run before embedding indexing; semantic and hybrid require at least one indexed vector.
- Expanded 12-query hand-labelled synthetic fixture with six candidate docs per query.
- Evaluation script compares Precision@3, Recall@3 and MRR@3 across semantic, lexical and hybrid modes.
- Tests cover lexical retrieval before indexing, hybrid fusion after indexing, semantic retrieval, top-K validation and tenant partition isolation.
Trade-offs:
- BM25 adds no new dependency or external service.
- RRF combines ranks rather than adding raw scores with incompatible scales.
- pgvector is deferred: this small synthetic fixture provides no representative performance evidence to justify its operational cost.
- No actual-model benchmark numbers have been recorded; the evaluator requires a model download/cache.
- The benchmark labels are synthetic and need independent review and hard negatives.
- Tenant ID remains caller supplied and is not a security boundary.

## Engineering log template
For every milestone, record date, commit, problem, hypothesis, implementation, test command/result, baseline, experiment, measured result, trade-offs, known limitations and next action.

## Metric integrity
Only measured values from recorded test runs may be presented as achievements on a CV. Synthetic benchmark results must be identified as synthetic.
\n\n## Milestone 6: Retrieval evaluation hardening (v0.6.0)\nStatus: Implementation committed; GitHub Actions verification pending.\nDeliverables:\n- Expanded the labelled synthetic retrieval fixture to 20 queries with hard near-miss candidates, a multi-relevant query and an unanswerable query.\n- Evaluator reports Precision@3, Recall@3, MRR@3 and HitRate@3, plus per-query top-K IDs and answerability counts.\n- Added metric tests for multiple relevant documents, unanswerable queries and missed relevant documents.\nLimitations:\n- Labels remain hand-authored synthetic judgments and have not been independently adjudicated.\n- Real local embedding-model evaluation has not been run in this environment; no ranking metrics are claimed.\n- The unanswerable case is a fixture only; no abstention classifier or answer-generation gate exists yet.\n- pgvector remains deferred until representative latency and corpus-size measurements exist.\nNext: review labels, run the actual model benchmark, record results, then begin grounded answer generation only after retrieval behavior has been reviewed.\n

## Milestone 6 verification update
- GitHub Actions run 51013675776 completed successfully; the test job and all listed steps have conclusion `success`.
- Added `.github/workflows/retrieval-benchmark.yml`, a manually triggered real-model evaluation workflow. It installs backend dependencies, runs the 20-query evaluator using FastEmbed, and uploads `retrieval-evaluation.json` for 30 days.
- Updated README, architecture, changelog and engineering master document with run instructions and the benchmark's current unexecuted status.
- The real-model workflow has not yet been triggered. No actual-model retrieval metrics are available or claimed.
- Next: trigger the workflow from GitHub Actions, inspect the artifact, review relevance labels, then decide whether grounded drafting should begin.
