# Changelog\n\n## Unreleased - Reproducible real-model benchmark\n- Added a manual GitHub Actions workflow to run the actual FastEmbed model over the 20-query retrieval fixture.\n- Workflow uploads the JSON evaluation report as a 30-day artifact; regular CI remains deterministic and model-download-free.\n- The benchmark workflow is committed but has not yet been executed; no real-model metrics are claimed.\n\n## 0.6.0 - Retrieval evaluation hardening\n- Expanded the synthetic fixture from 12 to 20 queries, including hard near-miss negatives, one multi-relevant query and one unanswerable query.\n- Added per-query top-K rankings and answerable/unanswerable counts to the evaluator output.\n- Added HitRate@3 alongside Precision@3, Recall@3 and MRR@3.\n- Added metric unit tests for multiple relevant documents, unanswerable cases and misses.\n- Explicitly documented that the benchmark is synthetic and does not evaluate abstention classification.\n\n# Changelog

## 0.5.0 - Retrieval quality baseline
- Added dependency-free BM25 lexical retrieval.
- Added explicit semantic, lexical and hybrid search strategies; hybrid is the default.
- Added reciprocal-rank fusion (RRF) to combine semantic and lexical rank lists.
- Expanded the synthetic relevance fixture to 12 support queries with six candidate documents each.
- Updated the evaluation script to compare Precision@3, Recall@3 and MRR@3 across all three strategies.
- Added tests for lexical search before embedding indexing, hybrid retrieval, strategy validation and tenant isolation.
- Updated README, architecture and engineering records.

Known limitations:
- Caller-supplied tenant_id is not authentication or authorization.
- Embeddings use JSON storage and exact in-memory scoring; pgvector is not implemented.
- First real embedding run downloads model artifacts.
- The 12-query fixture is hand-labelled synthetic data and is not production quality evidence.
- BM25 has not been load or performance tested; no learned reranker.
- No OCR, LLM generation, reviewer workflow or deployment.

## 0.4.0 - Retrieval foundation
- Added FastEmbed local embedding integration with a configurable model and BAAI/bge-small-en-v1.5 default.
- Added SQLAlchemy embedding records with tenant, model and vector metadata.
- Added explicit tenant indexing and top-K semantic search API endpoints.
- Added exact cosine similarity scoring over active knowledge sources.
- Added a small synthetic labelled retrieval fixture and Precision@K, Recall@K and MRR evaluator.
- Added deterministic fake-embedder tests so CI does not download model files.
- Updated README, architecture and engineering records.

Known limitations:
- Caller-supplied tenant_id is not authentication or authorization.
- Embedding vectors use JSON storage and exact in-memory scoring; pgvector and approximate search are not implemented.
- First real embedding run downloads model artifacts.
- Evaluation fixture is intentionally small and synthetic; no production quality claims.
- No OCR, hybrid search, reranking, LLM generation, reviewer workflow or deployment.
