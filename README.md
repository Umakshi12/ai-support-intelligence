# AI Support Intelligence & Resolution System

A production-minded AI support operations platform for SaaS teams. It is designed to ingest support tickets, retrieve evidence from approved company knowledge, prepare grounded response drafts, and require human approval before a response can be sent.

> **Current status: v0.6.0 retrieval evaluation hardening.** Implemented: FastAPI ticket intake/validation, PDF/DOCX/TXT parsing, SQLAlchemy knowledge persistence and lifecycle, local embedding generation through FastEmbed, BM25 lexical retrieval, semantic retrieval, reciprocal-rank-fusion hybrid retrieval, tenant-filtered top-K results, and a 20-query synthetic comparison benchmark with adversarial near-miss and unanswerable cases. Not yet implemented: authentication, pgvector, learned reranking, LLM answer generation, reviewer UI or deployment.

## Principles
- Human approval is mandatory before any customer-facing response is sent.
- AI outputs must be traceable to retrieved evidence.
- Unknown or sensitive requests should be escalated, not guessed.
- Evaluation must be reproducible and honestly reported.
- Use synthetic data only; never commit real customer data or secrets.
- Uploaded files are parsed in memory; extracted text, chunks and embedding vectors are persisted in the configured database.

## Repository layout
- `backend/`: FastAPI service, SQLAlchemy models and tests
- `data/`: synthetic ticket and retrieval evaluation data
- `docs/`: product, architecture, evaluation and decision records
- `scripts/`: deterministic dataset generator and retrieval evaluator
- `frontend/`: planned Next.js reviewer workspace

## Quick start
Python 3.11+ recommended.

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

By default, SQLAlchemy uses a local SQLite file at `backend/knowledge.db`. This file is ignored by Git. To use PostgreSQL, set `DATABASE_URL` before starting the app, for example:

```bash
export DATABASE_URL="postgresql+psycopg://user:password@localhost:5432/ai_support"
```

The application creates missing tables at startup for this development milestone. A versioned migration system (Alembic) is not added yet.

Open http://127.0.0.1:8000/docs

## Tests
```bash
cd backend
pytest -q
```

Retrieval tests use a deterministic fake embedding model, so CI does not download model weights or depend on external model hosting.

## Generate the ticket benchmark
From the repository root:
```bash
python scripts/generate_dataset.py
```
The generator creates 1,000 fictional tickets and 700/150/150 train/validation/test splits with a fixed seed. The split is deterministic but not stratified. Templates are an initial scaffold and require human review before being treated as a serious benchmark.

## Knowledge API

- `POST /api/v1/knowledge/preview`: parse a document without persisting it
- `POST /api/v1/knowledge/sources`: persist a PDF, DOCX or UTF-8 TXT source and its chunks
- `GET /api/v1/knowledge/sources?tenant_id=...`: list active sources for a tenant
- `GET /api/v1/knowledge/sources/{source_id}?tenant_id=...`: fetch a source and its chunks
- `DELETE /api/v1/knowledge/sources/{source_id}?tenant_id=...`: soft-delete a source
- `POST /api/v1/knowledge/index?tenant_id=...`: create missing embeddings for active tenant chunks
- `POST /api/v1/knowledge/search?tenant_id=...`: search using semantic, lexical or hybrid ranking

### Index and search example

Upload a document using multipart fields `tenant_id` and `file`, then index the tenant's active chunks:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/knowledge/index?tenant_id=demo"
```

The first indexing request loads the default local model, `BAAI/bge-small-en-v1.5`, through FastEmbed. It may download model files and therefore needs initial network access; subsequent runs use the local model cache. Set `EMBEDDING_MODEL` to a FastEmbed-supported text embedding model name to change it. Use a consistent model name for indexing and search.

Search with hybrid ranking (default):

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/knowledge/search?tenant_id=demo" \\
  -H "Content-Type: application/json" \\
  -d '{"query":"How long does a billing refund take?","top_k":5,"strategy":"hybrid"}'
```

Choose a strategy:
- `semantic`: cosine similarity between query and stored local embeddings. Requires indexing first.
- `lexical`: dependency-free BM25 ranking over active tenant chunks. Does not require embedding generation.
- `hybrid`: reciprocal-rank fusion (RRF) combines BM25 and semantic rankings. Requires embeddings to exist; lexical candidates are still considered.

The response includes chunk/source metadata and ranking scores. `top_k` is limited to 1–20. Only active sources belonging to the supplied tenant partition are eligible.

### Compare retrieval strategies

```bash
# From repository root, after installing backend requirements
python scripts/evaluate_retrieval.py
```

The evaluator compares semantic, BM25 lexical and hybrid RRF ranking using Precision@3, Recall@3, MRR@3 and HitRate@3 over 20 hand-labelled synthetic support questions. The fixture includes near-miss negatives, one query with multiple relevant documents, and an unanswerable query. The report includes per-query top-K IDs and answerable/unanswerable counts. The first run downloads the embedding model. The fixture is a controlled regression benchmark, not representative production evidence; labels are hand-authored and need independent review. The unanswerable case does not implement or evaluate an abstention classifier.\n\nTo run the real-model benchmark on GitHub-hosted infrastructure, open **Actions → Real embedding retrieval benchmark → Run workflow** on the `main` branch. The manually triggered workflow installs the same backend requirements, downloads/loads the configured FastEmbed model, runs all 20 cases, and uploads `retrieval-evaluation.json` as a 30-day workflow artifact. This is separate from regular CI so ordinary tests remain deterministic and do not download model weights. The workflow has not yet been run as part of this change; do not treat benchmark metrics as available until its artifact exists.

## Source lifecycle
- Re-uploading identical content for the same tenant is idempotent and returns the existing source.
- Uploading changed content with the same filename creates the next version number.
- Deletion is soft: the source is hidden from normal list/get and retrieval operations while its records remain available for a future retention policy.
- Re-uploading a previously soft-deleted identical document reactivates that source record.
- Chunk identifiers are tenant-scoped to prevent cross-tenant primary-key collisions.

## Security boundary warning
Authentication and authorization are not implemented yet. The current `tenant_id` form/query parameter is caller-supplied and is only a development partitioning mechanism. It is not proof of identity and must not be exposed to untrusted users or used for real customer data. A later auth milestone must derive tenant identity from a verified principal, not trust request parameters.

## Safety and limitations
The current API does not call an LLM or send messages to customers. The approval flag is represented in the ticket model; a full approve/edit/reject workflow and server-side send gate are future work. Scanned/image-only PDFs may return no text; OCR is not included. Embeddings are stored as JSON vectors and compared in application memory; pgvector indexing, approximate nearest-neighbour search, hybrid database-level query planning, learned reranking and background indexing are not included. BM25 is a small-corpus implementation and has not been performance-tested. Schema migrations, backups, retention controls, authentication, production hardening and deployment are also not included. No production performance or retrieval-quality claims are made.

## Milestones
1. Foundation: API, schemas, synthetic dataset generator, tests and docs.
2. Knowledge ingestion: parsing, validation, metadata and deterministic chunking.
3. Knowledge persistence: SQLAlchemy source/chunk tables, tenant partition key, versions, idempotency and soft-delete lifecycle.
4. Retrieval foundation: local embeddings, persisted vectors, tenant-filtered top-K cosine search, synthetic evaluation fixture.
5. Retrieval quality baseline: BM25 lexical search, semantic search, RRF hybrid search, expanded synthetic comparison fixture.
6. Draft generation: grounded answers, citations, refusal and abstention.
7. Human review: approve/edit/reject, immutable audit events and send gate.
8. Evaluation and production hardening: measured quality, migrations, auth/RBAC, observability and deployment.

## License
MIT. See [LICENSE](LICENSE).
