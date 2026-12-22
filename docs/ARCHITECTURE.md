# Architecture

## Current implementation
A modular FastAPI application with Pydantic schemas, SQLAlchemy persistence for knowledge sources, chunks and embedding vectors, and a temporary in-memory ticket repository.

## Target architecture
- Next.js + TypeScript: ticket inbox, ticket detail, reviewer workspace and analytics.
- FastAPI: API boundary, validation, workflow orchestration and domain services.
- PostgreSQL: durable tickets, users, documents, review decisions and audit events.
- pgvector: a candidate future backend, not implemented. Adopt only when corpus-size and latency measurements justify it.
- FastEmbed local model: CPU-friendly embeddings to minimize recurring API cost.
- Configurable local LLM: response generation experiments only after retrieval quality is evaluated.
- Redis: background ingestion and evaluation jobs when needed.

## Knowledge ingestion and lifecycle
1. Upload PDF, DOCX or UTF-8 TXT.
2. Validate extension, signature and size; parse in memory.
3. Normalize text and split into deterministic overlapping chunks.
4. Fingerprint original bytes with SHA-256.
5. Persist a source record and chunk rows in one SQLAlchemy transaction.
6. Deduplicate identical content per tenant; increment version for changed content under the same filename.
7. Soft-delete sources so normal retrieval excludes them while preserving lifecycle history.

## Retrieval flow (v0.5.0)
1. Client calls the tenant indexing endpoint after ingestion to create local FastEmbed vectors.
2. Semantic retrieval embeds the query and computes exact cosine similarity against that tenant's active chunks.
3. Lexical retrieval tokenizes text and computes BM25 scores over active chunks; it does not require embeddings.
4. Hybrid retrieval independently ranks BM25 and semantic candidates, then combines the ranked lists with reciprocal-rank fusion (RRF).
5. Search returns top-K chunk/source metadata and strategy-specific scores.
6. Evaluation compares semantic, lexical and hybrid retrieval on a 20-query hand-labelled synthetic dataset using Precision@3, Recall@3, MRR@3 and HitRate@3, with per-query rankings and answerable/unanswerable counts.

## Reproducible real-model benchmark\n- Regular CI uses deterministic fake embeddings and does not download model weights.\n- `.github/workflows/retrieval-benchmark.yml` is manually triggered through GitHub Actions and runs the same evaluator with the configured FastEmbed model.\n- The workflow writes `retrieval-evaluation.json` and uploads it as a 30-day artifact.\n- This workflow has been committed but not yet run; no actual-model metric values are available until the artifact is produced and reviewed.\n\n## Ranking details
- BM25 uses k1=1.5 and b=0.75 with lower-case alphanumeric tokenization.
- RRF uses reciprocal rank contributions with k=60; it avoids directly adding scores from incomparable ranking systems.
- Semantic scores are cosine similarity values.
- Lexical and semantic candidate lists may differ when embeddings are only partially indexed; hybrid fusion includes candidates from either list.
- The current implementation is exact and in-process. It is a baseline, not a large-scale search engine. The evaluation fixture includes lexical/semantic near-misses, one query with multiple relevant documents and one unanswerable query; its labels are synthetic and not independently adjudicated.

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
4. BM25 + semantic RRF provides lexical exact-term matching and semantic similarity without another hosted service.
5. Keep JSON vector storage and exact scoring until corpus and latency measurements justify pgvector; no scaling claims are made.
6. Human approval by default: safer and aligned with product requirements.
7. Keep tenant identity out of caller trust until authentication and authorization are implemented.
