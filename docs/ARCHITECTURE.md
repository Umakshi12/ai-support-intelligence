# Architecture

## Current implementation
A modular FastAPI application with Pydantic schemas, SQLAlchemy persistence for knowledge sources, chunks and embedding vectors, and a temporary in-memory ticket repository.

## Target architecture
- Next.js + TypeScript: ticket inbox, ticket detail, reviewer workspace and analytics.
- FastAPI: API boundary, validation, workflow orchestration and domain services.
- PostgreSQL: durable tickets, users, documents, review decisions and audit events.
- pgvector: candidate future backend, not implemented. Adopt only when corpus-size and latency measurements justify it.
- FastEmbed local model: CPU-friendly embeddings to minimize recurring API cost.
- Configurable local LLM: response generation experiments after retrieval and evidence quality are reviewed.
- Redis: background ingestion and evaluation jobs when needed.

## Knowledge ingestion and lifecycle
1. Upload PDF, DOCX or UTF-8 TXT.
2. Validate extension, signature and size; parse in memory.
3. Normalize text and split into deterministic overlapping chunks.
4. Fingerprint original bytes with SHA-256.
5. Persist a source record and chunk rows in one SQLAlchemy transaction.
6. Deduplicate identical content per tenant; increment version for changed content under the same filename.
7. Soft-delete sources so normal retrieval excludes them while preserving lifecycle history.

## Retrieval flow (v0.6.0)
1. Client calls the tenant indexing endpoint after ingestion to create local FastEmbed vectors.
2. Semantic retrieval embeds the query and computes exact cosine similarity against that tenant's active chunks.
3. Lexical retrieval tokenizes text and computes BM25 scores over active tenant chunks.
4. Hybrid retrieval combines semantic and BM25 ranked lists with reciprocal-rank fusion (RRF).
5. Search returns top-K chunk/source metadata and strategy-specific scores.
6. Evaluation compares semantic, lexical and hybrid retrieval on a 20-query synthetic dataset using Precision@3, Recall@3, MRR@3 and HitRate@3.

## Real-model benchmark (2026-12-22)
The manually triggered workflow `.github/workflows/retrieval-benchmark.yml` completed successfully in [GitHub Actions run 51015014022](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51015014022). It loaded the configured FastEmbed model and evaluated 20 synthetic queries (19 answerable, one unanswerable).

| Strategy | Precision@3 | Recall@3 | MRR@3 | HitRate@3 |
|---|---:|---:|---:|---:|
| Semantic | 0.3333 | 0.9500 | **0.9500** | 0.9500 |
| BM25 lexical | 0.2833 | 0.8000 | 0.7167 | 0.8000 |
| Hybrid RRF | 0.3333 | 0.9500 | 0.8167 | 0.9500 |

Semantic ranked the first relevant result highest on average for this fixture. Hybrid tied semantic on recall and hit rate but had a lower MRR. The benchmark does not justify changing the hybrid API default because the fixture is small and labels are not independently adjudicated. Full summary: [retrieval benchmark report](../reports/retrieval-evaluation-2026-12-22.md).

## Ranking details
- BM25 uses k1=1.5 and b=0.75 with lower-case alphanumeric tokenization.
- RRF uses reciprocal-rank contributions with k=60; it avoids directly adding scores from incomparable ranking systems.
- Semantic scores are cosine similarity values.
- Lexical and semantic candidate lists may differ when embeddings are only partially indexed; hybrid fusion includes candidates from either list.
- The current implementation is exact and in-process. It is a baseline, not a large-scale search engine.
- The evaluation fixture includes near-misses, one query with multiple relevant documents and one unanswerable query. Labels are synthetic and not independently adjudicated.
- The unanswerable query still receives top-K candidates; no abstention classifier or confidence gate exists.

## Request flow
Ticket intake -> validation -> classification -> retrieval -> grounded draft -> quality gate -> human review -> approved response record.

## Trust boundaries
- Customer text and uploaded documents are untrusted input.
- Retrieved text is evidence, not executable instruction.
- Model output is untrusted until validated and reviewed.
- The backend must reject any send action without a valid approval record.
- Current tenant_id request parameters are development-only partition keys. A verified authenticated principal must supply tenant identity before multi-user exposure.

## Decisions
1. Modular monolith first: lower operational overhead while boundaries remain explicit.
2. SQLAlchemy with SQLite locally and PostgreSQL as the intended shared relational store.
3. Local embedding model via FastEmbed: no per-request embedding API bill; first model load requires model download access.
4. BM25 + semantic RRF remains available as a hybrid option, but measured performance on this small fixture does not show an aggregate improvement over semantic retrieval.
5. Keep JSON vector storage and exact scoring until corpus and latency measurements justify pgvector; no scaling claims are made.
6. Human approval by default: safer and aligned with product requirements.
7. Keep tenant identity out of caller trust until authentication and authorization are implemented.
