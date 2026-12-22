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
Status: Code and tests committed. GitHub Actions run 51012410255 completed successfully on commit 48024c2a6b3dcd12b187b80fac05ac59030a7b5d.
Deliverables:
- Dependency-free BM25 lexical ranking.
- Semantic ranking retained as a separate strategy.
- Hybrid reciprocal-rank fusion (RRF) with k=60.
- Search API accepts semantic, lexical or hybrid strategy; hybrid is default.
- Expanded hand-labelled synthetic fixture and strategy comparison evaluator.
Trade-offs:
- BM25 adds no new dependency or external service.
- RRF combines ranks rather than adding raw scores with incompatible scales.
- pgvector deferred: no representative performance evidence justified its operational cost.
- Tenant ID remains caller supplied and is not a security boundary.

## Milestone 6: Retrieval evaluation hardening (v0.6.0)
Status: Implementation and tests passed in GitHub Actions run 51013675776. The manually triggered real-model benchmark completed successfully in run 51015014022.
Deliverables:
- Expanded the synthetic retrieval fixture to 20 queries with hard near-miss candidates, a multi-relevant query and an unanswerable query.
- Evaluator reports Precision@3, Recall@3, MRR@3 and HitRate@3, per-query top-K IDs and answerability counts.
- Added metric tests for multiple relevant documents, unanswerable queries and misses.
- Added a manual GitHub Actions workflow for the actual configured FastEmbed model.
- Recorded results in `reports/retrieval-evaluation-2026-12-22.md`.

### Real-model result
20 queries: 19 answerable and 1 unanswerable; K=3.

| Strategy | Precision@3 | Recall@3 | MRR@3 | HitRate@3 |
|---|---:|---:|---:|---:|
| Semantic | 0.3333 | 0.9500 | **0.9500** | 0.9500 |
| BM25 lexical | 0.2833 | 0.8000 | 0.7167 | 0.8000 |
| Hybrid RRF | 0.3333 | 0.9500 | 0.8167 | 0.9500 |

Interpretation: semantic achieved the highest MRR@3 in this synthetic fixture. Hybrid tied semantic on recall and hit rate but had a lower MRR. This is not enough evidence to change the API default. The unanswerable query still received candidates from every strategy, so abstention is not implemented.

Limitations:
- Relevance labels are hand-authored synthetic judgments and have not been independently adjudicated.
- Only one unanswerable case; no abstention classifier or confidence calibration.
- No latency, throughput, cost, answer faithfulness or representative-corpus measurements.
- No production quality claims.

## Next milestone: Milestone 7 - grounded answer drafting
1. Review and expand relevance judgments; improve per-query score diagnostics before selecting a retrieval default.
2. Add a local/open-source-first generation adapter behind a provider interface.
3. Define a structured draft response with answer text, exact source/chunk citations, evidence status, escalation reason and review status.
4. Implement deterministic abstention behavior for insufficient evidence and test unsupported-claim cases.
5. Keep sending disabled until a separate server-enforced human approval and audit workflow is implemented.

## Engineering log template
For every milestone, record date, commit, problem, hypothesis, implementation, test command/result, baseline, experiment, measured result, trade-offs, known limitations and next action.

## Metric integrity
Only measured values from recorded test runs may be presented as achievements on a CV. Synthetic benchmark results must be identified as synthetic.
