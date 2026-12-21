# AI Support Intelligence & Resolution System

A production-minded AI support operations platform for SaaS teams. It is designed to ingest support tickets, retrieve evidence from approved company knowledge, prepare grounded response drafts, and require human approval before a response can be sent.

> **Current status: v0.1.0 foundation.** Implemented: FastAPI ticket intake/validation, temporary in-memory ticket storage, synthetic benchmark generator, tests and engineering documentation. Not yet implemented: RAG, model inference, reviewer UI, durable database, authentication or deployment.

## Principles
- Human approval is mandatory before any customer-facing response is sent.
- AI outputs must be traceable to retrieved evidence.
- Unknown or sensitive requests should be escalated, not guessed.
- Evaluation must be reproducible and honestly reported.
- Use synthetic data only; never commit real customer data or secrets.

## Repository layout
- `backend/`: FastAPI service and tests
- `data/`: synthetic benchmark data (generated locally)
- `docs/`: product, architecture, evaluation and decision records
- `scripts/`: deterministic dataset generator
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

Open http://127.0.0.1:8000/docs

## Tests
```bash
cd backend
pytest -q
```

## Generate the benchmark
From the repository root:
```bash
python scripts/generate_dataset.py
```
The generator creates 1,000 fictional tickets and 700/150/150 train/validation/test splits with a fixed seed. The split is deterministic but not stratified. Templates are an initial scaffold and require human review before being treated as a serious benchmark.

## API
- `GET /health`: service health
- `POST /api/v1/tickets/validate`: validate a ticket payload without persisting it
- `POST /api/v1/tickets`: create an in-memory ticket record
- `GET /api/v1/tickets/{ticket_id}`: retrieve an in-memory record

The in-memory store resets when the process restarts and will be replaced by PostgreSQL in a later milestone.

## Safety and limitations
The current API does not call an LLM or send messages to customers. The approval flag is represented in the ticket model; a full approve/edit/reject workflow and server-side send gate are future work. No production performance claims are made.

## Milestones
1. Foundation: API, schemas, synthetic dataset generator, tests and docs.
2. Knowledge ingestion: document parsing, chunking, metadata and source tracking.
3. Retrieval: local embeddings, pgvector, retrieval baseline and reranking.
4. Draft generation: grounded answers, citations, refusal and abstention.
5. Human review: approve/edit/reject, immutable audit events and send gate.
6. Evaluation: classification, retrieval, faithfulness, correctness, escalation, latency and cost.
7. Production hardening: persistence, auth/RBAC, observability, Docker and deployment.

## License
MIT. See [LICENSE](LICENSE).
