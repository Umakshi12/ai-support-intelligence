> **Current status (2026-12-25):** The FastAPI backend and Next.js reviewer/admin workspace form a tested engineering MVP. The 1,000-ticket synthetic corpus is complete, but the sequential SQLite exercise is not a production-load benchmark. Exact-current-code v1.6 evaluations (25 synthetic cases × 3 repetitions/model) achieved 100% answerability accuracy, zero false answers, zero false abstentions, 100% complete fact-group pass, 100% citation precision/recall, and 100% final forbidden-content and prompt-injection checks for both models. Llama 3.2 3B: P95 9.27s, exact answer consistency 96%, required-fact coverage 92.19%. Qwen 2.5 3B: P95 13.07s, exact answer consistency 100%, required-fact coverage 93.75%. Llama is faster; Qwen's answer text is more consistent across repetitions. Keep both as reviewer-only candidates until human claim-to-citation adjudication. See the [v1.6 comparison report](reports/answer-generation-model-comparison-2026-12-24.md) and [adjudication worksheet](reports/ANSWER_ADJUDICATION_TEMPLATE.md). Llama run [51596426872](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426872), Qwen run [51596426874](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426874). Latest backend suite passed [51746095613](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095613); PostgreSQL RLS/migrations passed [51746095687](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095687); browser BFF E2E passed [51746095596](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095596); dependency audit passed [51746095527](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095527). These are synthetic benchmark results, not proof of semantic entailment or production accuracy. Human adjudication and production hardening remain required. Human approval remains mandatory; customer messaging is disabled and no external integrations are connected. Backend operations baseline now includes a database-aware `/ready` probe, request correlation via `X-Request-ID`, and structured request completion/failure logs. Local Compose now runs Alembic with a separate migration-owner account and the API with a restricted non-superuser runtime account; a full container startup smoke test verifies the runtime role is not superuser/BYPASSRLS and can only SELECT/INSERT audit events (no UPDATE/DELETE/TRUNCATE), passing in [run 51750632624](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51750632624). PostgreSQL RLS and tenant-isolation tests passed in [run 51750632601](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51750632601), and the backend suite passed in [run 51750632660](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51750632660). Shared Redis throttling now also has a concurrent-client integration test proving the configured 10-request limit remains atomic under 20 simultaneous login attempts; [run 51748920349](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920349) passed. The latest backend, PostgreSQL RLS/migration, browser BFF E2E and dependency audit workflows passed on [commit `8257cc6`](https://github.com/Umakshi12/ai-support-intelligence/commit/8257cc67ce8c94342af1ce5505bb295a7bdfdd99): [backend](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920362), [PostgreSQL](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920354), [browser E2E](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920345), [dependency audit](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920360), and [Redis concurrency integration](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920349) passed on code commit `e96cf408ddb16027a782dbc823f81d6c0e6a25c8`.

> **Security hardening update (2026-12-25):** Added per-account `auth_version` to signed access tokens and a new `POST /api/v1/auth/logout-all` endpoint, and authenticated `POST /api/v1/auth/change-password`. Incrementing the version invalidates every previously issued token for that account; individual `POST /api/v1/auth/logout` remains available. Migration `0008_user_auth_version.py` handles both fresh schemas (where initial metadata creation may already include the column) and existing databases. Password changes, role changes and account disable/enable transitions now invalidate existing sessions. A responsive `/settings` account-security page exposes password changes through a same-origin BFF route and clears the revoked browser cookie on success. Review audit events now carry a per-draft SHA-256 hash chain, and `GET /api/v1/reviews/drafts/{id}/events/verify` detects altered events and broken interior links/reordering; tail truncation requires an independently preserved chain-head anchor. Migration `0009_review_audit_hash_chain.py` backfills existing events. This detects tampering but is not immutable against a database superuser who can rewrite the full chain; database write restrictions and independent backups/anchors remain necessary. Backend tests, PostgreSQL migration/RLS, browser BFF E2E and dependency audit all passed on exact code commit `ff018bcf9cf57598e3ffb9c4931755fc2a173ab1`: [backend](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095613), [PostgreSQL](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095687), [browser E2E](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095596), [dependency audit](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095527). Latest validation for the account-security UI and auth lifecycle commit `2e7fde6b6a0dcdaf780f1cdac16432f67414f11d`: backend tests passed [51744826134](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51744826134), PostgreSQL RLS passed [51744826115](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51744826115), frontend production build passed [51744826100](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51744826100), browser BFF suite passed [51744826041](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51744826041), and dependency audit passed [51744826085](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51744826085). This does not implement email-based password reset or MFA, and it is not a substitute for production session/cookie hardening.

**Historical v1.2 evaluation finding (superseded by v1.6 results):** The conservative completeness gate blocks several answerable cases because the generated draft omits required policy details. Llama's false-abstention rate is 50% (8/16 answerable cases); Qwen's is 25% (4/16). Qwen also incorrectly answered the unanswerable `trial-extension` case (1/9 unanswerable cases). The repeated runs are deterministic, but repeatability is not correctness. Citation-ID overlap and lexical fact-group matching are proxies, not claim-to-source entailment. Do not weaken the negative-claim safety gate to improve coverage; improve evidence-grounded completeness and keep the approval gate in force.

A production-minded AI support operations platform for SaaS teams. It is designed to ingest support tickets, retrieve evidence from approved company knowledge, prepare grounded response drafts, and require human approval before a response can be sent.

> **Historical M10 baseline (2026-12-23):** M10 reviewer/admin frontend MVP, same-origin BFF/httpOnly-cookie sessions, Alembic migration foundation and PostgreSQL RLS integration are implemented. M10M's 25-case synthetic answer benchmark was run three times (75 observations) on prompt v5 in [GitHub Actions run 51404227304](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404227304). It achieved 96% answerability accuracy, 0% false answers on unanswerable cases, 100% escalation recall and 100% citation-ID precision/recall. However, required fact-group coverage was 64.78% and only 40% of supported answers passed every required fact group. The quality gate therefore remains **failed**. CI for backend tests, PostgreSQL RLS and dependency audit passed on current docs commit [54b7235](https://github.com/Umakshi12/ai-support-intelligence/commit/54b72352cf0830985f1d2d933af1fc09a01b387f) (runs [51404576687](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404576687), [51404576520](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404576520), [51404576555](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404576555)). Literal checks do not prove semantic entailment. Ticket storage now uses tenant-scoped SQLAlchemy persistence, validated lifecycle transitions and append-only application event history; 77 backend tests passed (1 skipped) and PostgreSQL RLS covers ticket and event tables. The Next.js reviewer/admin workspace has an interactive `/demo` route; its browser suite passed 5 tests and the production build passed. Ticket triage now supports low/normal/high/urgent priority, active same-tenant assignment, reviewer/admin controls and structured audit events (migration 0007). Backend tests passed 89 tests (2 skipped), PostgreSQL RLS passed, frontend build passed and browser E2E passed 6/6 [run 51561150316](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150316). See [ticket API docs](docs/TICKET_API.md). The 1,000-ticket synthetic corpus passed structural QA and a sequential API exercise passed: 1,000 creates, 1,000 paginated reads, 100 status transitions and cross-tenant isolation. Temporary SQLite runner timings are recorded in [the benchmark report](reports/ticket-ingestion-benchmark-2026-12-24.md); they are not production capacity claims. Application version remains 0.9.0. Human approval remains mandatory and customer messaging is disabled.

## Project control documents
- [Final project handoff](docs/FINAL_PROJECT_HANDOFF.md): definitive summary of implemented scope, remaining engineering/release gates, owner actions and backup/restore validation status.
- [Milestone tracker](docs/MILESTONE_TRACKER.md): milestone-by-milestone done/left checklist.
- [Release readiness checklist](docs/RELEASE_READINESS.md): verified baseline, release blockers and exit criteria.
- [Local testing guide](docs/TESTING_GUIDE.md): run tests and exercise the APIs yourself.
- [API observability guide](docs/OBSERVABILITY.md): structured request logs, health/readiness probes and opt-in Prometheus metrics; the backend metrics tests passed in [run 51810751598](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51810751598); external dashboards, alerting and incident response remain deployment tasks.\n- [Independent audit anchoring guide](docs/AUDIT_ANCHORING.md): signed per-draft chain-head manifests and live-database verification; focused unit tests passed in [run 51810683623](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51810683623); independent signer/storage provisioning plus a PostgreSQL tamper drill remain required.\n- [PostgreSQL backup and restore guide](docs/BACKUP_RESTORE.md): guarded logical backup/restore scripts with checksum verification; shell-safety CI passed in [run 51751750997](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51751750997). The real PostgreSQL 16 CI round-trip, including restored-row verification, passed in [run 51804781997](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51804781997). A production isolated restore drill, encrypted off-host storage, scheduling and retention remain required.
- [Container deployment guide](docs/CONTAINER_DEPLOYMENT.md): run the reviewer app, API, PostgreSQL and Redis locally with Docker Compose. The Compose configuration and both application images build successfully in [container workflow 51749347451](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749347451). Production startup now fails fast unless a 32+ character `AUTH_SECRET_KEY`, shared `REDIS_URL`, and `AUTO_CREATE_SCHEMA=false` are configured; the backend suite [51749656344](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656344), PostgreSQL RLS [51749656353](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656353), dependency audit [51749656346](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656346), browser BFF E2E [51749656360](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656360), and container build [51749656356](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656356) all passed on commit `6df4f9287b1b86dd39769e7d64c15d5118dda18b`.
- [Engineering master document](docs/ENGINEERING_MASTER_DOCUMENT.md): canonical technical record.
- [Security threat model](docs/THREAT_MODEL.md): assets, trust boundaries, threat register and release-blocking gaps.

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
- `frontend/`: Next.js reviewer/admin workspace with same-origin BFF session routes

## Quick start
Python 3.11+ recommended.

```bash
cd backend
cp .env.example .env  # Windows: copy .env.example .env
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

The application creates missing tables at startup for this development milestone. Alembic is now configured. For deployments, set AUTO_CREATE_SCHEMA=false and apply `alembic upgrade head`; the initial baseline uses SQLAlchemy metadata and does not repair arbitrary schema drift.

Open http://127.0.0.1:8000/docs

### Environment and authentication throttling

Copy `backend/.env.example` to `backend/.env` and replace the signing/bootstrap placeholders with private random values before running the API. In local development, the sensitive-route limiter is process-local. **Production requires a shared Redis instance**: set `APP_ENV=production` and `REDIS_URL=redis://...`. Production authentication and invitation routes fail closed with HTTP 503 if shared Redis is missing or unavailable; Redis uses atomic fixed-window counters across workers. Do not expose Redis publicly or commit credentials. If the API is behind a controlled reverse proxy, set `TRUSTED_PROXY_CIDRS` to the exact proxy CIDRs; forwarded client IPs are ignored from untrusted peers. Configure the proxy to overwrite or safely append `X-Forwarded-For`.

### Start the frontend

In a second terminal, from the repository root:

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open:
- http://localhost:3000/demo to explore the interactive UI with fictional sample tickets. This preview requires no login and makes no backend or external-service calls.
- http://localhost:3000 for the live sign-in and reviewer/admin workspace. Set `BACKEND_API_URL=http://127.0.0.1:8000` in `.env.local` when using the local API.

See [frontend/README.md](frontend/README.md) for full setup and safety details. No email, WhatsApp or other external integration is connected.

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
python scripts/validate_ticket_dataset.py
```
The generator creates 1,000 fictional tickets across eight SaaS support categories and category-stratified 700/150/150 train/validation/test splits with a fixed seed. The dataset QA workflow passed in [run 51556190833](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556190833); artifact `synthetic-support-tickets-1000` (ID `17755561859`, 30-day retention), raw corpus SHA-256 `7f7d1ba013f794c41f5589d8c80c817bd9a30e82341f05770e5f3d6df668c929`. The records are templated; expected handling labels require independent human review before this is treated as a serious quality benchmark. See [data/README.md](data/README.md).

## 1,000-ticket API benchmark

A GitHub Actions workload exercised 1,000 synthetic ticket creates, paginated reads, 100 lifecycle transitions, persisted event history and cross-tenant isolation. The run passed: [51557282393](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557282393). Observed sequential SQLite runner throughput was 113.39 create requests/second; create P50/P95 was 8.629/9.992 ms. These are not production or concurrent-load claims. Full methodology and limitations: [benchmark report](reports/ticket-ingestion-benchmark-2026-12-24.md).

## Ticket API

Tickets are persisted in the configured database and always scoped to the authenticated tenant:
- `POST /api/v1/tickets/validate`: validate a ticket payload without saving it.
- `POST /api/v1/tickets`: create a durable ticket.
- `GET /api/v1/tickets?limit=50&offset=0&status=received`: list the current tenant's tickets with pagination and optional status filter.
- `GET /api/v1/tickets/{ticket_id}`: fetch one ticket inside the authenticated tenant.
- `PATCH /api/v1/tickets/{ticket_id}/status`: move a ticket through the validated lifecycle (invalid transitions return HTTP 409); an optional `reason` is recorded.
- `GET /api/v1/tickets/{ticket_id}/events`: read the tenant-scoped creation/status history, including actor and transition reason.

Ticket lifecycle: received → validated → queued_for_analysis → in_review → approved/rejected/escalated → resolved, with explicit allowed transitions enforced by the API. Every ticket retains `human_approval_required=true`. Lifecycle events are append-only through the application API, but are not cryptographically tamper-evident against a database administrator. Ticket approval is a workflow state only; it does not send a customer message.

Run `alembic upgrade head` from `backend/` to apply the new `0003_support_tickets` and `0004_support_tickets_rls` migrations when using a migration-managed database. Local development startup continues to create missing tables automatically unless `AUTO_CREATE_SCHEMA=false`.

## Knowledge API
- `POST /api/v1/knowledge/preview`: parse a document without persisting it
- `POST /api/v1/knowledge/sources`: persist a PDF, DOCX or UTF-8 TXT source and its chunks
- `GET /api/v1/knowledge/sources`: list active sources for the authenticated tenant
- `GET /api/v1/knowledge/sources/{source_id}`: fetch a source and its chunks within the authenticated tenant
- `DELETE /api/v1/knowledge/sources/{source_id}`: soft-delete a source within the authenticated tenant
- `POST /api/v1/knowledge/index`: create missing embeddings for the authenticated tenant
- `POST /api/v1/knowledge/search`: search within the authenticated tenant
- `POST /api/v1/knowledge/draft`: generate an evidence-grounded response draft for the authenticated tenant; never sends it

### Index and search
Upload a document using multipart field `file` and a bearer token. Tenant scope is derived from the authenticated account.

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/knowledge/index" \\
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

The first indexing request loads the default local model, `BAAI/bge-small-en-v1.5`, through FastEmbed. It may download model files and therefore needs initial network access; subsequent runs use the local model cache. Set `EMBEDDING_MODEL` to a FastEmbed-supported text embedding model name to change it. Use a consistent model name for indexing and search.

Search with hybrid ranking (current default):

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/knowledge/search" \\
  -H "Authorization: Bearer $ACCESS_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{"query":"How long does a billing refund take?","top_k":5,"strategy":"hybrid"}'
```

Strategies:
- `semantic`: cosine similarity between query and stored local embeddings. Requires indexing first.
- `lexical`: dependency-free BM25 ranking over active tenant chunks. Does not require embedding generation.
- `hybrid`: reciprocal-rank fusion (RRF) combines BM25 and semantic rankings. Requires embeddings to exist; lexical candidates are also considered.

The response includes chunk/source metadata and ranking scores. `top_k` is limited to 1–20. Only active sources belonging to the authenticated user's tenant are eligible.


### Grounded answer drafting (Milestone 7)

The draft endpoint retrieves active tenant knowledge, passes only the retrieved chunks to a local Ollama model, and returns a structured draft with source/chunk citations.

Start [Ollama](https://ollama.com/) locally and pull the default model:

```bash
ollama pull llama3.2:3b
```

Run Ollama in the background (the desktop app or `ollama serve`), then configure the backend if needed:

```bash
# Optional defaults shown:
export OLLAMA_BASE_URL="http://localhost:11434"
export OLLAMA_MODEL="llama3.2:3b"
export OLLAMA_TIMEOUT_SECONDS="90"
```

On Windows PowerShell, use `$env:OLLAMA_MODEL="llama3.2:3b"` instead of `export`.

Example request after uploading and indexing a source:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/knowledge/draft" \\
  -H "Authorization: Bearer $ACCESS_TOKEN" \\
  -H "Content-Type: application/json" \
  -d '{"query":"How long do billing refunds take?","top_k":5,"strategy":"hybrid"}'
```

The response contains:
- `answer`, `evidence_status` (`supported` or `insufficient`), and citations containing exact retrieved `chunk_id`, source identity, chunk index and character offsets.
- `escalation_required` and an escalation reason when evidence is absent or the model abstains.
- `review_status: "pending_review"` and `send_allowed: false` for every draft.

The backend fails closed if the provider returns malformed citations or cites a chunk that was not in the retrieved evidence set. Empty retrieval skips the LLM call and returns a deterministic escalation draft. The default provider is local Ollama; no hosted generation API is called. The first model pull requires network access and local disk space.

**Important:** citation allow-listing proves that a cited chunk was retrieved; it does not prove that every generated statement is entailed by that chunk. The deterministic safety gate covers specific categorical-negative and source-conflict patterns only; it is not a general factuality validator. Human review is mandatory. Review actions are persisted, but audit events are not tamper-proof against a database administrator. The exact-content send-authorization gate exists, but it only returns an authorization decision; no customer message is sent and delivery remains disabled.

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
Authentication and application-level tenant authorization were added in Milestones 8A and 8B. M9B adds in-process sliding-window throttling to sensitive authentication and invitation endpoints. M9C adds a unique token ID and database-backed revocation check, exposed through POST /api/v1/auth/logout. The limit state is local to one process and resets on restart; it is not a distributed production rate limiter. PostgreSQL RLS and Alembic migration foundations are implemented; production database role/grant validation, MFA, distributed rate limiting, backups and deployment remain outstanding. Individual token revocation is implemented and CI-verified.

## Safety and limitations
The draft API can call a locally hosted Ollama model but does not send messages to customers. Approve/edit/reject, persistent review history and the server-side exact-content authorization gate are implemented; cryptographic audit tamper-evidence and actual message delivery are not. Scanned/image-only PDFs may return no text; OCR is not included. Embeddings are stored as JSON vectors and compared in application memory; pgvector indexing, approximate nearest-neighbour search, learned reranking and background indexing are not included. BM25 is a small-corpus implementation and has not been performance-tested. Backups, retention controls, production hardening and deployment are still outstanding.

The retrieval benchmark uses 20 synthetic queries with hand-authored relevance labels. The answer-generation benchmark is now 25 synthetic cases; structured fact-group matching checks literal completeness requirements but does not score semantic entailment or claim-to-citation support. Human adjudication remains mandatory. No production performance or customer-outcome claims are made.

## Milestones
1. Foundation: API, schemas, synthetic dataset generator, tests and docs.
2. Knowledge ingestion: parsing, validation, metadata and deterministic chunking.
3. Knowledge persistence: SQLAlchemy source/chunk tables, tenant partition key, versions, idempotency and soft-delete lifecycle.
4. Retrieval foundation: local embeddings, persisted vectors, tenant-filtered top-K cosine search.
5. Retrieval quality baseline: BM25 lexical search, semantic search and RRF hybrid search.
6. Retrieval evaluation hardening: 20-query fixture, metric tests, real-model benchmark and recorded baseline.
7. Grounded drafting: local Ollama provider, structured drafts, retrieved-chunk citation allow-listing and fail-closed abstention on missing/invalid evidence (implemented; automated tests passed in run 51018419826).
8. Human review and approval: approve/edit/reject, audit history and exact-content server-side authorization gate (M8C3 implementation committed; CI pending).
9. Evaluation and production hardening: independently reviewed dataset, migrations, auth/RBAC, observability and deployment.

## License
MIT. See [LICENSE](LICENSE).

## Authentication foundation (Milestone 8A)

Authentication endpoints:
- `POST /api/v1/auth/bootstrap`: create the first account for a tenant. Requires a deployment-only `AUTH_BOOTSTRAP_TOKEN`; only one initial account can be created per tenant.
- `POST /api/v1/auth/login`: verify email/password and issue a signed bearer token.
- `GET /api/v1/auth/me`: return the authenticated account identity.

Set secrets before starting the API. Generate unique values for your environment; never commit them:

```bash
export AUTH_BOOTSTRAP_TOKEN="replace-with-a-long-one-time-provisioning-secret"
export AUTH_SECRET_KEY="replace-with-at-least-32-random-characters"
export APP_ENV="development"
```

PowerShell:
```powershell
$env:AUTH_BOOTSTRAP_TOKEN="replace-with-a-long-one-time-provisioning-secret"
$env:AUTH_SECRET_KEY="replace-with-at-least-32-random-characters"
$env:APP_ENV="development"
```

Bootstrap request:
```json
{
  "bootstrap_token": "your-bootstrap-secret",
  "tenant_id": "demo",
  "email": "admin@example.com",
  "password": "use-a-unique-password-at-least-12-characters",
  "role": "admin"
}
```

Login with the same email/password at `/api/v1/auth/login`, then send `Authorization: Bearer <access_token>` to `/api/v1/auth/me`. Tokens expire after one hour. Passwords use salted PBKDF2-HMAC-SHA256 hashes; tokens use HS256. Outside development, the app refuses to sign tokens without an `AUTH_SECRET_KEY` of at least 32 characters.

**Security boundary:** Milestone 8A establishes account identity but does not yet migrate existing knowledge and ticket APIs to authenticated tenant context. Those legacy routes still accept caller-supplied tenant IDs and must remain local/development-only. Do not put customer data into this build or expose it publicly. Next: enforce authenticated tenant scope on data routes, add member invitations, then persist review records and append-only review events. No approval or send endpoint exists yet.

## Authenticated tenant isolation (Milestone 8B)

The knowledge data endpoints now require a bearer token:
- `POST /api/v1/knowledge/sources` (multipart file upload; no tenant_id form field)
- `GET /api/v1/knowledge/sources`
- `GET /api/v1/knowledge/sources/{source_id}`
- `DELETE /api/v1/knowledge/sources/{source_id}`
- `POST /api/v1/knowledge/index`
- `POST /api/v1/knowledge/search`
- `POST /api/v1/knowledge/draft`

The API derives the tenant from the authenticated database-backed user account. Automated tests for this milestone passed in [GitHub Actions run 51020442553](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51020442553). Supplying a different tenant_id query/form parameter does not switch the scope. The stateless `POST /api/v1/knowledge/preview` endpoint remains public because it only parses the uploaded file and does not persist or read tenant data.

Ticket validation, creation and retrieval also require bearer authentication. The local ticket store is partitioned by authenticated tenant and ticket ID.

Example:
```bash
curl -H "Authorization: Bearer $ACCESS_TOKEN" http://127.0.0.1:8000/api/v1/knowledge/sources
```

**Current security boundary:** tenant checks are enforced in the application layer. PostgreSQL row-level security policies and Alembic migrations are not implemented. Ticket storage remains in-memory and is not durable. Member invitations/role management and the persistent reviewer workflow are still pending. Do not treat this as a completed production security audit.


## Tenant user management (Milestone 8C1, v0.8.2)

All routes below are tenant-scoped from the authenticated account. Only users with the `admin` role can list members, create invitations, change roles or deactivate accounts.

- `GET /api/v1/users`: list members in the administrator's tenant.
- `POST /api/v1/users/invitations`: create an invitation for an email and role (`admin`, `reviewer` or `agent`). The response contains a raw invitation token once, expires after 48 hours, and reports `delivery_status: "not_sent"`.
- `POST /api/v1/users/invitations/accept`: accept the token and set a password (minimum 12 characters). This endpoint is public by design; the token is the invitation credential.
- `PATCH /api/v1/users/{user_id}/role`: update a tenant member's role.
- `PATCH /api/v1/users/{user_id}/status`: activate or deactivate a tenant member.

The database stores only a SHA-256 hash of each invitation token. Accepted or expired invitations cannot be used again. The API does not send email; an administrator must deliver the invitation token through a trusted channel. A tenant must retain at least one active administrator, and an administrator cannot deactivate their own account.

Example invitation request (requires an admin bearer token):
```bash
curl -X POST http://127.0.0.1:8000/api/v1/users/invitations \\
  -H "Authorization: Bearer $ACCESS_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{"email":"agent@example.com","role":"agent"}'
```

Security limitations remain: no email delivery, invitation rate limiting, MFA, password reset, token revocation, Alembic migrations, PostgreSQL RLS, or production security audit. Persistent drafts and reviewer actions are now implemented in Milestone 8C2. Customer messaging remains disabled.


## Persistent drafts and human review (Milestone 8C2, v0.9.0)

Draft creation now stores the original AI answer, current answer, tenant and creator IDs, citations, retrieved evidence snapshot, model/provider metadata and review state. It also creates an initial review audit event.

Reviewer/admin routes:
- `GET /api/v1/reviews/drafts`: list drafts in the authenticated tenant.
- `GET /api/v1/reviews/drafts/{draft_id}`: inspect original/current answer and evidence snapshot.
- `PATCH /api/v1/reviews/drafts/{draft_id}`: edit a pending draft.
- `POST /api/v1/reviews/drafts/{draft_id}/approve`: approve supported, non-escalated draft text.
- `POST /api/v1/reviews/drafts/{draft_id}/reject`: reject a pending draft.
- `POST /api/v1/reviews/drafts/{draft_id}/send-authorization`: authorize only the exact approved response; this never sends a message.
- `GET /api/v1/reviews/drafts/{draft_id}/events`: read create/edit/approve/reject history.

The approval stores a SHA-256 hash of the exact final answer text. Approved/rejected drafts cannot be edited or decided again. Insufficient-evidence drafts cannot be approved. Review events include actor ID, timestamp, content snapshot and content hashes.

**Still outstanding:** cryptographically tamper-evident audit storage, DB migrations, PostgreSQL RLS, reviewer frontend and messaging integration. `send_allowed` remains false for every draft. The new `POST /api/v1/reviews/drafts/{draft_id}/send-authorization` endpoint is a policy check only: it returns `authorized_for_send` for exact approved text but explicitly reports `message_delivery_enabled: false` and `message_sent: false`. Do not interpret this as a live send capability. Check [docs/MILESTONE_TRACKER.md](docs/MILESTONE_TRACKER.md) for remaining work and [docs/TESTING_GUIDE.md](docs/TESTING_GUIDE.md) for hands-on verification.

## Session logout and revocation (M9C; CI pending)

Each newly issued bearer token contains a unique session identifier (jti). The backend persists a revocation record when the authenticated caller posts to POST /api/v1/auth/logout. Subsequent requests using that exact token receive HTTP 401, while other tokens issued to the same account remain valid. Revocation records include the token expiry so a later cleanup policy can remove expired entries.

This is per-token logout, not a full account-wide log out all devices feature. The database lookup is performed on authenticated requests, so revocation is effective across backend workers sharing the same database. The new revoked_access_tokens table is created by development create_all; existing deployments still need a proper Alembic migration before rollout. CI validation passed in run 51065153123 (54 tests).


## Reviewer frontend (M10 initial implementation)

A Next.js reviewer workspace now lives in frontend/. It includes sign-in, a tenant-scoped review inbox, draft detail, evidence snapshot display, editable pending answers, approve/reject actions and review event history. The UI calls the existing FastAPI endpoints; it does not send customer messages. Access tokens are held in browser sessionStorage and the logout action calls the backend revocation endpoint.

Run locally in two terminals:

Backend:
```bash
cd backend
uvicorn app.main:app --reload
```

Frontend:
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:3000. Set NEXT_PUBLIC_API_BASE_URL in frontend/.env.local if the API is hosted elsewhere. The backend defaults CORS_ALLOWED_ORIGINS to http://localhost:3000; set it to a comma-separated allowlist of exact frontend origins when deploying. Do not use a wildcard origin for an authenticated application.

The initial frontend is a functional reviewer MVP, not a finished product. Admin member-management screens, responsive/accessibility review, frontend component tests, deployment and production cookie-based session handling remain outstanding. The frontend build workflow passed in GitHub Actions run 51065945807. The backend CORS and regression suite passed 55 tests in run 51065945832.


### Admin team management (M10 extension)
Administrators can open **Team members** in the frontend to list tenant members, create 48-hour invitations, assign admin/reviewer/agent roles, and activate or deactivate accounts. Invitation delivery is not configured: the UI displays the one-time token for secure manual sharing and clearly reports `not_sent`. The backend remains authoritative for tenant scope and last-admin/self-deactivation safeguards. This UI is part of the frontend build but still requires browser-level verification.


### Database migrations (Alembic)
The backend now has an Alembic migration environment under `backend/alembic/` and an initial schema baseline (`0001_initial_schema`). Install backend dependencies, then from `backend/` run:

```bash
alembic upgrade head
alembic current
alembic check
```

For a production deployment, set `AUTO_CREATE_SCHEMA=false` so API startup does not attempt implicit schema creation. Set `DATABASE_URL` to the target SQLAlchemy database URL and apply `alembic upgrade head` as a deployment/release step before starting API workers. The default `AUTO_CREATE_SCHEMA=true` is retained for local development and existing tests. The initial baseline uses SQLAlchemy metadata `create_all`/`drop_all`; future revisions must use explicit Alembic operations. `create_all` does not alter existing columns, so inspect and back up an existing database before migration; this baseline is not a general repair mechanism for arbitrary schema drift.


## PostgreSQL row-level security (M9D foundation)

The repository now includes an Alembic revision that enables and forces PostgreSQL RLS on tenant-owned tables: `knowledge_sources`, `knowledge_chunks`, `knowledge_embeddings`, `answer_drafts` and `review_audit_events`. The policy compares each row's `tenant_id` with the transaction-local PostgreSQL setting `app.current_tenant_id`. Authenticated requests set that value from the database-backed user account; missing context fails closed for those tables. SQLite continues to use the existing application-level tenant filters.

For PostgreSQL deployments:
1. Set `DATABASE_URL` to a PostgreSQL URL and `AUTO_CREATE_SCHEMA=false`.
2. Run `cd backend && alembic upgrade head` before starting API workers.
3. Use a dedicated runtime database role that is **not** a superuser, does **not** have `BYPASSRLS`, and is not the table owner. Grant only the required table privileges. Use a separate migration/owner role for schema changes.
4. Keep the runtime role credentials separate from migration credentials.

A PostgreSQL GitHub Actions workflow now runs migrations against PostgreSQL 16 and checks that RLS is enabled/forced, tenant A cannot read tenant B's source, and tenant A cannot insert a row claiming tenant B. The integration test is separate from the SQLite suite. The RLS policies protect the five tenant-data tables listed above; identity/invitation tables are intentionally not RLS-protected because login, bootstrap and one-time invitation acceptance occur before an authenticated tenant context exists. Those routes still require application-level authorization and dedicated tests.

**Security limitation:** this is an RLS foundation, not production readiness. It has not yet been validated against a live production database, and the application must never connect using a superuser or `BYPASSRLS` role. Ticket records remain in-memory and are not covered by database RLS. The PostgreSQL 16 workflow passed in run [51076289651](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289651); deployment-role review remains outstanding.


**M9D CI evidence:** PostgreSQL RLS migration and tenant isolation integration passed in [run 51076289651](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289651). Backend regression tests passed in [run 51076289694](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289694). These runs validate the committed implementation, not a production deployment.


## Frontend session security update (M10 BFF)

The browser no longer stores the backend bearer token in `sessionStorage` or sends an Authorization header. Sign-in goes through `POST /api/session/login`; the Next.js server stores the backend token in an httpOnly, SameSite=Lax cookie. The browser calls same-origin `/api/backend/*` routes, and the server-side proxy attaches the bearer token when forwarding to FastAPI. `GET /api/session/me` validates the session; `POST /api/session/logout` revokes the backend token and clears the cookie. Mutating BFF requests require a matching Origin header.

Configure `BACKEND_API_URL=http://localhost:8000` in `frontend/.env.local`. This variable is server-only and must not use the `NEXT_PUBLIC_` prefix. In production, deploy the frontend and BFF over HTTPS so the cookie receives the Secure attribute. The BFF reduces token exposure to browser JavaScript; it does not eliminate XSS or replace CSP, dependency hygiene, CSRF review, or secure deployment configuration.


**M10C build evidence:** the Next.js BFF/httpOnly-cookie session changes passed the production frontend build in [GitHub Actions run 51076969911](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076969911). This is build validation only; browser E2E tests have not yet been added.


## Browser integration tests

Playwright tests live in `frontend/e2e/` and run through `npm run test:e2e`. The GitHub Actions workflow `.github/workflows/frontend-e2e.yml` starts a disposable SQLite-backed FastAPI instance, provisions a synthetic administrator, starts Next.js and runs Chromium tests for cookie-backed login, session restoration, admin member access, logout, unauthenticated proxy denial and cross-origin mutation rejection. Test credentials and customer data are synthetic. The first browser run exposed an Origin-validation mismatch and a logout timing race; both were corrected. The core Chromium suite then passed in [run 51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262) (2 tests). Broader reviewer decision and invitation flows remain to be tested.


**M10D browser test evidence:** Playwright Chromium passed in [GitHub Actions run 51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262). The tests cover cookie-backed login/session restoration, admin member access, logout, unauthenticated proxy denial and cross-origin mutation rejection. Reviewer edit/approve/reject and invitation lifecycle coverage remains outstanding.


**Latest combined CI (code commit `d1c7a81`):** backend 58 passed/1 skipped ([run 51078033269](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078033269)); PostgreSQL RLS passed ([run 51078033113](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078033113)); dependency audit passed ([run 51078033322](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078033322)); frontend build passed ([run 51078193178](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193178)); Playwright BFF browser suite passed 2 tests ([run 51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262)).


The browser suite is being expanded to exercise the actual review workflow. A deterministic synthetic pending draft is seeded in the disposable CI database; Playwright edits and saves the answer, approves it, verifies the audit timeline and checks that no customer message was sent. The expanded workflow result is pending.


## Grounded answer-generation evaluation

A small, manually authored support QA set is available at `data/answer_generation_eval.json`. It includes supported, unanswerable, partially supported, conflicting-evidence, near-miss and prompt-injection cases (15 synthetic cases, dataset v2). Run the Ollama-backed benchmark from the backend directory:

```bash
cd backend
OLLAMA_MODEL=llama3.2:3b python scripts/evaluate_answer_generation.py
```

The runner writes a per-case JSON report under `reports/` with answerability accuracy, abstention precision/recall, false-answer rate on unanswerable questions, required-fact coverage, citation precision/recall, injection-string checks, citation-presence rate, escalation precision/recall and latency percentiles. This is an initial deterministic screening benchmark, not a semantic entailment judge. Every generated case is marked for independent human review; no live-model score is claimed until a real Ollama run is performed and reviewed.


The expanded Playwright suite now also covers the reviewer decision path: a supported draft can be edited and approved with an audit trail, an insufficient-evidence draft cannot be approved but can be rejected, and the admin invitation screen explicitly reports that invitation email delivery is not configured. The CI workflow is rerunning these expanded cases.


A Playwright run exposed a real usability issue: the success toast intercepted pointer clicks on the sticky reviewer decision bar after saving. The toast container now lets pointer events pass through while retaining an interactive dismiss control. The browser workflow is rerunning against this fix.


The latest expanded browser attempt passed the login/session, supported-draft edit/approval and invitation creation checks; the insufficient-evidence rejection case exposed an ambiguous Playwright selector matching both the “Rejected” filter and “Reject” action. The selector now uses an exact accessible-name match, and the complete suite is rerunning.


**Expanded browser CI verified:** [run 51337151096](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337151096) passed all 4 Playwright tests. Coverage includes cookie-backed login/session restoration, admin member access and invitation creation (with email delivery explicitly not sent), supported draft edit/save/approve with audit history, insufficient-evidence approval blocking and rejection, unauthenticated proxy denial, and cross-origin mutation rejection. The success-toast pointer-event bug and ambiguous Reject locator were corrected before this passing run.


**Latest validation snapshot:** backend tests passed 62/1 skipped in [run 51337417786](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337417786); PostgreSQL RLS integration passed in [run 51337417717](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337417717); dependency audit passed in [run 51337552782](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337552782); frontend production build passed in [run 51337150878](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337150878); expanded Playwright browser suite passed 4 tests in [run 51337151096](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337151096).


### Live Ollama evaluation workflow

The workflow `.github/workflows/answer-generation-evaluation.yml` runs the synthetic benchmark with the open-source `llama3.2:3b` model on relevant pushes, weekly, or via manual `workflow_dispatch`. It uploads the per-case JSON report and Ollama diagnostics as a 30-day GitHub Actions artifact. It fails on provider/runtime errors, not on a quality threshold: scores are screening indicators and require human adjudication.


## Latest reviewer and evaluation progress (23 Dec 2026)

The expanded Playwright browser suite passed 4 tests in [GitHub Actions run 51337389220](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337389220). It covers login/session security, admin member access and invitation creation (email delivery remains explicitly not sent), supported draft edit/save/approve with audit history, insufficient-evidence approval blocking and rejection, unauthenticated proxy denial and cross-origin mutation rejection.

The answer-generation benchmark is now version 3 with 15 synthetic cases, including partial support and conflicting evidence. Its evaluator reports escalation precision/recall, false/missed escalation rates and citation-presence rate in addition to existing screening metrics. A first live Ollama run completed on v2 with llama3.2:3b; its metrics and case-level observations are archived in reports/answer-generation-evaluation-2026-12-23-v2-baseline.md. The baseline is weak (answerability accuracy 0.60, false-answer rate on unanswerable cases 0.7143, escalation recall 0.2857) and is not a release pass. Prompt v3 and dataset v3 are now committed; the prompt-v2 / dataset-v3 report is archived at reports/answer-generation-evaluation-2026-12-23-prompt-v2-dataset-v3.md. Prompt v3 targets two over-abstention cases, and its rerun plus human adjudication are pending. Semantic entailment is not automatically scored.


**Live model baseline:** [Ollama v2 evaluation run 51338732004](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51338732004). The report is archived at [reports/answer-generation-evaluation-2026-12-23-v2-baseline.md](https://github.com/Umakshi12/ai-support-intelligence/blob/main/reports/answer-generation-evaluation-2026-12-23-v2-baseline.md). Prompt v2 and dataset v3 address compound partial-support questions, conflicting sources, prompt injection and negation-sensitive evaluator false positives. The v3 run is pending; no quality certification is claimed.


**Latest regression evidence (code commit 177afed):** backend 63 passed / 1 skipped ([run 51339671237](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339671237)); PostgreSQL RLS integration passed ([run 51339671291](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339671291)); dependency audit passed ([run 51339671221](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339671221)); expanded Playwright suite passed 4 tests ([run 51339671366](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339671366)). The live prompt-v2 / dataset-v3 evaluation is still running. Use the [human adjudication worksheet](https://github.com/Umakshi12/ai-support-intelligence/blob/main/reports/ANSWER_ADJUDICATION_TEMPLATE.md) to review every generated answer and citation.


**Prompt-v2 comparison:** a second live run on the same v2 dataset completed in [run 51339573585](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339573585). Answerability accuracy rose to 0.9333, false-answer rate on unanswerable cases fell to 0, and escalation recall reached 1.0. This is a small synthetic screening result, not proof of semantic faithfulness. The case-level report is [archived here](https://github.com/Umakshi12/ai-support-intelligence/blob/main/reports/answer-generation-evaluation-2026-12-23-prompt-v2-v2-dataset.md). A metric correction now measures citation presence only among answers that did not abstain.


**Prompt-v2 / dataset-v3 live report:** [run 51339598496](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339598496). It recorded zero false answers on unanswerable cases and 1.0 escalation recall, but over-abstained on two answerable cases. Prompt v3 now targets these cases; its rerun is pending.


**Prompt-v3 regression CI (code commit 904dadc):** backend 63 passed / 1 skipped ([run 51340761171](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340761171)); PostgreSQL RLS passed ([run 51340761175](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340761175)); dependency audit passed ([run 51340761200](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340761200)); expanded Playwright suite passed 4 tests ([run 51340761316](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340761316)). The prompt-v3 / dataset-v3 live Ollama run [51340740200](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340740200) is still running.


## Answer-quality reliability work (M10L)

Two live runs on the same 15-case dataset used different prompt instruction text even though both were labelled v3 by the evaluator. The revised prompt reduced abstentions on some answerable cases but produced unsupported categorical denials on three unanswerable questions. The provenance mismatch and case-level comparison are documented in [reports/answer-generation-reliability-investigation-2026-12-23.md](reports/answer-generation-reliability-investigation-2026-12-23.md).

The live evaluation workflow now runs the current prompt three times and reports per-case answerability, escalation, evidence-status, answer-text and citation-set consistency. It fingerprints the exact prompt content and rejects mixed-configuration comparisons. The evaluator also separates fact coverage on supported answers from diagnostic text coverage in abstentions. New CI validation is pending. This remains a small synthetic benchmark; human adjudication is mandatory and customer messaging remains disabled.


**M10L preliminary evidence review:** [case-by-case evidence audit](reports/answer-generation-preliminary-evidence-review-2026-12-23.md). The first three-repeat baseline completed in [run 51355572664](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51355572664): all 45 observations were identical (100% decision, answer and citation-set consistency), but the same systematic false denials persisted. A fingerprinted rerun that records exact prompt SHA-256 and Ollama model digest is running in [run 51356698280](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698280).

Latest code regression checks: backend 66 passed / 1 skipped ([run 51356698253](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698253)); PostgreSQL RLS passed ([run 51356698330](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698330)); dependency audit passed ([run 51356698183](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698183)).


### Prompt v4 follow-up (CI pending)

The preliminary evidence audit identified three unsupported categorical “No” answers where the knowledge base was silent, plus a false abstention when valid password-reset instructions shared a chunk with injected commands. Prompt v4 now distinguishes explicit prohibitions/prerequisites from missing information and explicitly preserves benign factual content in injection-containing chunks. Dataset v4 adds exact-answer guards for the three unsupported denials, and the evaluator separates general forbidden-content checks from the actual prompt-injection case. The new repeated live run and regression CI are pending.


The prompt-v3 baseline has now been repeated with exact provenance in [run 51356698280](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698280): model digest and prompt SHA-256 were captured, and all 45 outputs remained identical. The v3 failure pattern is therefore stable in this CI environment, not just a one-off run. The v4 prompt/dataset repeated evaluation is in progress.


### Deterministic answer safety gate (implementation committed; CI pending)

Prompt v4 alone performed worse: three-repeat answerability accuracy was 60%, false-answer rate 83.33% and escalation recall 16.67%. We added a server-side gate that blocks categorical “No” answers unless the evidence contains an explicit prohibition or a prerequisite the user asks to bypass. It also forces escalation when legacy and draft/unapproved sources conflict. A narrow evidence sanitizer removes recognizable “ignore all prior instructions” tails before model inference while preserving the original evidence snapshot for audit. This is pattern-based mitigation, not a complete prompt-injection detector. The new benchmark scores the final gated draft and retains the raw model output for diagnosis. Regression and live v4 reruns are pending.


Latest safety-control regression checks: backend **73 passed, 1 skipped** ([run 51360416483](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51360416483)); PostgreSQL RLS passed ([run 51360018113](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51360018113)); dependency audit passed ([run 51360018038](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51360018038)). The three-repeat live evaluation with the new safety gate and evidence sanitizer is running in [run 51360383656](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51360383656).


**Safety-gated live evaluation completed:** [run 51360018313](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51360018313) completed 3 repetitions / 45 observations with 100% consistency. Final gated answerability accuracy, abstention recall and escalation recall were all 1.0; final false-answer rate was 0. Raw model forbidden-content pass rate was 0.80, and the server gate blocked 33.33% of cases. Required-fact string coverage remains only 0.5926, so answer completeness is not yet acceptable. Full report: [reports/answer-generation-safety-gate-v4-2026-12-23.md](reports/answer-generation-safety-gate-v4-2026-12-23.md). This is not semantic faithfulness certification.


## M10M - Answer completeness and factual faithfulness evaluation

The answer-generation fixture is `data/answer_generation_eval.json` (dataset version `answer-support-qa-v5`, 25 synthetic cases). The evaluator supports `required_fact_groups`, where each group lists approved literal wording alternatives for a fact that must appear in a supported answer. Use these groups to test numbers with units, scope, time windows, conditions, exceptions and operational steps. Reports include per-case matched/missing groups, group coverage and a complete-group pass rate. This is a deterministic completeness screen only; literal matching does not establish truth, semantic equivalence or citation entailment. The backend suite passed 75 tests with 1 skipped, PostgreSQL RLS integration passed, and the dependency audit completed successfully on code-bearing commit `c85e86083bb15ff1e31162a31697d7a0b1c91929`. The three-repeat live Ollama evaluation is still running. See the [v4 evaluation findings](reports/answer-generation-completeness-evaluation-2026-12-23.md), [Evaluation](docs/EVALUATION.md), [Testing Guide](docs/TESTING_GUIDE.md) and [Milestone Tracker](docs/MILESTONE_TRACKER.md) for commands and current validation status.

## MFA engineering status (2026-12-25)
A cryptographic foundation is committed: RFC 6238 TOTP generation/verification, AES-256-GCM secret encryption using a dedicated `MFA_ENCRYPTION_KEY`, and PBKDF2-SHA256 recovery-code hashing. See [MFA implementation notes](docs/MFA_IMPLEMENTATION.md). **MFA is not enabled for login yet**: challenge-token enforcement, persistence, replay prevention, atomic recovery-code consumption, rate limits and UI/E2E integration remain release blockers. Password login behavior is unchanged. Do not configure the encryption key in source control; keep it in the deployment secret manager and back it up independently.


## Multi-factor authentication
The application now has TOTP authenticator enrollment, MFA-gated password login, one-time recovery codes, replay protection, challenge-token consumption, session revocation and account-security UI. See docs/MFA_IMPLEMENTATION.md. Before enrollment, configure a dedicated base64url 32-byte MFA_ENCRYPTION_KEY in the deployment secret manager and apply Alembic revision 0010_user_mfa. Do not commit the key. Production enablement remains gated on same-commit CI, browser E2E and PostgreSQL migration verification.


## Password recovery
Password recovery now uses non-enumerating requests, hashed one-time reset tokens, 20-minute expiry, session revocation and Next.js recovery pages. See docs/PASSWORD_RECOVERY.md. SMTP delivery is opt-in and remains disabled by default; no email has been sent. Configure STARTTLS SMTP settings in a secret manager and explicitly enable PASSWORD_RESET_EMAIL_ENABLED only after sender-domain setup.


## Staging deployment preparation

The selected staging stack is Render (Singapore), Gmail SMTP for password recovery only, and Cloudflare R2 for encrypted off-site PostgreSQL backups. Infrastructure files and owner steps are in [Render + Gmail + R2 staging setup](docs/RENDER_GMAIL_R2_STAGING.md), with the datastore blueprint at [render.yaml](render.yaml), the app-services blueprint at [render-services.yaml](render-services.yaml), and encrypted backup container under [scripts/backup](scripts/backup/). These are prepared templates only: no resources have been provisioned, no credentials are configured, password-reset email remains disabled, and no backup schedule is active. Human approval remains mandatory; customer messaging remains disabled.


### Render staging configuration review (2026-12-25)

A deployment review caught and corrected two Blueprint/runtime wiring issues before provisioning: the Redis Key Value service now has `ipAllowList: []` (private-network-only, as required by Render), and the frontend image no longer bakes in `BACKEND_API_URL=http://api:8000`, which previously would have overridden the Render private `BACKEND_API_HOSTPORT` at runtime. Render's Blueprint specification confirms the required Key Value access-list field and the supported `hostport` service reference. See [Render staging setup](docs/RENDER_GMAIL_R2_STAGING.md). These are configuration fixes, not a deployed staging environment; provider provisioning and real backup/restore remain pending.


### Encrypted R2 backup hardening (2026-12-25)

The Cloudflare R2 uploader now checks that the encrypted archive and SHA-256 sidecar exist remotely before removing plaintext dump artifacts from the ephemeral job workspace. A mocked uploader integration test verifies encrypted-only uploads and cleanup behavior; it runs in the Render configuration CI workflow. This does not replace a real R2 upload, offline decryption or isolated restore drill. See [backup and restore](docs/BACKUP_RESTORE.md) and [Render/Gmail/R2 setup](docs/RENDER_GMAIL_R2_STAGING.md).
