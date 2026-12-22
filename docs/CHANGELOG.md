# Changelog

## 2026-12-22 - Real-model retrieval benchmark recorded
- Executed the manual GitHub Actions real-model benchmark successfully (run 51015014022).
- Recorded semantic, BM25 lexical and hybrid RRF metrics over 20 synthetic queries.
- Added `reports/retrieval-evaluation-2026-12-22.md` with run metadata, metrics, interpretation, notable cases and limitations.
- Semantic retrieval achieved the highest MRR@3 (0.9500) in this fixture; semantic and hybrid tied on Recall@3 and HitRate@3 (0.9500).
- Kept hybrid as the API default pending a larger, independently reviewed benchmark; no strategy change was made.
- Clarified that the unanswerable query still returns candidates and does not represent abstention behavior.

## 0.6.0 - Retrieval evaluation hardening
- Expanded the synthetic fixture from 12 to 20 queries, including hard near-miss negatives, one multi-relevant query and one unanswerable query.
- Added per-query top-K rankings and answerable/unanswerable counts to evaluator output.
- Added HitRate@3 alongside Precision@3, Recall@3 and MRR@3.
- Added metric unit tests for multiple relevant documents, unanswerable cases and misses.
- Added a manually triggered real-model GitHub Actions benchmark workflow that uploads a JSON report artifact.

## 0.5.0 - Retrieval quality baseline
- Added dependency-free BM25 lexical retrieval.
- Added explicit semantic, lexical and hybrid search strategies; hybrid is the default.
- Added reciprocal-rank fusion (RRF) to combine semantic and lexical rank lists.
- Expanded the synthetic relevance fixture to 12 support queries with six candidate documents each.
- Updated the evaluation script to compare Precision@3, Recall@3 and MRR@3 across all three strategies.
- Added tests for lexical search before embedding indexing, hybrid retrieval, strategy validation and tenant isolation.

Known limitations:
- Caller-supplied tenant_id is not authentication or authorization.
- Embeddings use JSON storage and exact in-memory scoring; pgvector is not implemented.
- First real embedding run downloads model artifacts.
- The fixture is synthetic and hand-labelled; it is not production quality evidence.
- BM25 has not been load or performance tested; no learned reranker.
- No OCR, LLM generation, reviewer workflow or deployment.

## 0.4.0 - Retrieval foundation
- Added FastEmbed local embedding integration with a configurable model and BAAI/bge-small-en-v1.5 default.
- Added SQLAlchemy embedding records with tenant, model and vector metadata.
- Added explicit tenant indexing and top-K semantic search API endpoints.
- Added exact cosine similarity scoring over active knowledge sources.
- Added a small synthetic labelled retrieval fixture and metric evaluator.
- Added deterministic fake-embedder tests so CI does not download model files.
- Updated README, architecture and engineering records.

Known limitations:
- Caller-supplied tenant_id is not authentication or authorization.
- Embedding vectors use JSON storage and exact in-memory scoring; pgvector and approximate search are not implemented.
- First real embedding run downloads model artifacts.
- Evaluation fixture is intentionally small and synthetic; no production quality claims.
- No OCR, hybrid search, reranking, LLM generation, reviewer workflow or deployment.
