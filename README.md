# AI Support Intelligence & Resolution System

A production-minded AI support operations platform for SaaS teams. It is designed to ingest support tickets, retrieve evidence from approved company knowledge, prepare grounded response drafts, and require human approval before a response can be sent.

> **Current status: v0.6.0 retrieval evaluation hardening.** Implemented: FastAPI ticket intake/validation, PDF/DOCX/TXT parsing, SQLAlchemy knowledge persistence and lifecycle, local FastEmbed embeddings, BM25 lexical retrieval, semantic retrieval, reciprocal-rank-fusion hybrid retrieval, tenant-filtered top-K results, and a 20-query synthetic comparison benchmark. A real-model GitHub Actions benchmark completed successfully on 2026-12-22. Not yet implemented: authentication, pgvector, learned reranking, LLM answer generation, abstention, reviewer UI or deployment.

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
- `reports/`: checked-in benchmark summaries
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

### Index and search
Upload a document using multipart fields `tenant_id` and `file`, then index the tenant's active chunks:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/knowledge/index?tenant_id=demo"
```

The first indexing request loads the default local model, `BAAI/bge-small-en-v1.5`, through FastEmbed. It may download model files and therefore needs initial network access; subsequent runs use the local model cache. Set `EMBEDDING_MODEL` to a FastEmbed-supported text embedding model name to change it. Use a consistent model name for indexing and search.

Search with hybrid ranking (current default):

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/knowledge/search?tenant_id=demo" \\
  -H "Content-Type: application/json" \\
  -d '{"query":"How long does a billing refund take?","top_k":5,"strategy":"hybrid"}'
```

Strategies:
- `semantic`: cosine similarity between query and stored local embeddings. Requires indexing first.
- `lexical`: dependency-free BM25 ranking over active tenant chunks. Does not require embedding generation.
- `hybrid`: reciprocal-rank fusion (RRF) combines BM25 and semantic rankings. Requires embeddings to exist; lexical candidates are also considered.

The response includes chunk/source metadata and ranking scores. `top_k` is limited to 1–20. Only active sources belonging to the supplied tenant partition are eligible.

## Real-model retrieval benchmark

A manually triggered GitHub Actions run used the configured FastEmbed model on the 20-query synthetic fixture. Results at K=3:

| Strategy | Precision@3 | Recall@3 | MRR@3 | HitRate@3 |
|---|---:|---:|---:|---:|
| Semantic | 0.3333 | 0.9500 | **0.9500** | 0.9500 |
| BM25 lexical | 0.2833 | 0.8000 | 0.7167 | 0.8000 |
| Hybrid RRF | 0.3333 | 0.9500 | 0.8167 | 0.9500 |

- Run: [GitHub Actions run 51015014022](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51015014022)
- Artifact: `retrieval-evaluation-cc33cc6a55ff3f453b859ce36a1268b5e00f4ef0` (ID `17528682304`)
- Checked-in summary: [reports/retrieval-evaluation-2026-12-22.md](reports/retrieval-evaluation-2026-12-22.md)

Semantic retrieval had the highest MRR@3 in this fixture. Semantic and hybrid tied on Recall@3 and HitRate@3, while hybrid ranked the first relevant result lower on average. This is not enough evidence to change the API's hybrid default: the fixture is small, synthetic and hand-labelled. The single unanswerable query still returned three candidates for every strategy, demonstrating that retrieval alone does not provide abstention.

To reproduce on GitHub-hosted infrastructure, open **Actions → Real embedding retrieval benchmark → Run workflow** on `main`. The workflow uploads `retrieval-evaluation.json` as a 30-day artifact. Regular CI remains deterministic and does not download model weights.

## Source lifecycle
- Re-uploading identical content for the same tenant is idempotent and returns the existing source.
- Uploading changed content with the same filename creates the next version number.
- Deletion is soft: the source is hidden from normal list/get and retrieval operations while its records remain available for a future retention policy.
- Re-uploading a previously soft-deleted identical document reactivates that source record.
- Chunk identifiers are tenant-scoped to prevent cross-tenant primary-key collisions.

## Security boundary warning
Authentication and authorization are not implemented yet. The current `tenant_id` form/query parameter is caller-supplied and is only a development partitioning mechanism. It is not proof of identity and must not be exposed to untrusted users or used for real customer data. A later auth milestone must derive tenant identity from a verified principal, not trust request parameters.

## Safety and limitations
The current API does not call an LLM or send messages to customers. A full approve/edit/reject workflow and server-side send gate are future work. Scanned/image-only PDFs may return no text; OCR is not included. Embeddings are stored as JSON vectors and compared in application memory; pgvector indexing, approximate nearest-neighbour search, learned reranking and background indexing are not included. BM25 is a small-corpus implementation and has not been performance-tested. Schema migrations, backups, retention controls, authentication, production hardening and deployment are also not included.

The retrieval benchmark uses only 20 synthetic queries with hand-authored relevance labels that have not been independently adjudicated. It does not measure latency, throughput, cost, answer faithfulness or production performance. Its unanswerable case is not an abstention evaluation. No production performance or customer-outcome claims are made.

## Milestones
1. Foundation: API, schemas, synthetic dataset generator, tests and docs.
2. Knowledge ingestion: parsing, validation, metadata and deterministic chunking.
3. Knowledge persistence: SQLAlchemy source/chunk tables, tenant partition key, versions, idempotency and soft-delete lifecycle.
4. Retrieval foundation: local embeddings, persisted vectors, tenant-filtered top-K cosine search.
5. Retrieval quality baseline: BM25 lexical search, semantic search and RRF hybrid search.
6. Retrieval evaluation hardening: 20-query fixture, metric tests, real-model benchmark and recorded baseline.
7. Grounded drafting: model adapter, chunk-level citations, abstention and escalation.
8. Human review: approve/edit/reject, immutable audit events and server-enforced send gate.
9. Evaluation and production hardening: independently reviewed dataset, migrations, auth/RBAC, observability and deployment.

## License
MIT. See [LICENSE](LICENSE).
