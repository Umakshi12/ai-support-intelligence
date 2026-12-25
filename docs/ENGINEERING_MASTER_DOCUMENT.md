# Engineering Master Document

## Project identity
- Name: AI Support Intelligence & Resolution System
- Repository: https://github.com/Umakshi12/ai-support-intelligence
- Target customer: SaaS support organization
- Benchmark target: 1,000 synthetic support tickets
- Response policy: human approval before customer-facing sending
- Cost principle: free/open-source first

## Product objective
Build an AI-assisted support operations system that accepts tickets, classifies requests, retrieves evidence from approved knowledge, drafts a response with traceable citations, evaluates quality, and routes drafts through a mandatory human review gate.

## Current status snapshot (2026-12-25)

The project has reached a tested engineering MVP with a working reviewer/admin frontend. It is not approved for customer-facing production use.

### Verified engineering
- FastAPI backend and Next.js reviewer/admin workspace with authenticated ticket intake, triage, evidence review, draft editing, approval/rejection and audit history.
- Tenant-scoped SQLAlchemy persistence, PostgreSQL RLS integration, Redis-backed authentication throttling, same-origin BFF/httpOnly sessions and exact-content server-side approval authorization.
- PDF, DOCX and UTF-8 TXT ingestion; semantic, BM25 and hybrid retrieval; local Ollama answer generation; citation allow-listing and fail-closed safety/completeness checks.
- 1,000-ticket synthetic corpus and sequential SQLite API exercise completed. These do not establish production concurrency or AI-resolution quality.
- Latest backend suite passed [run 51746095613](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095613).
- PostgreSQL RLS/migration verification passed [run 51746095687](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095687); dependency audit passed [run 51746095527](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095527); browser BFF E2E passed [run 51746095596](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095596).
- Operations foundation added: `/health` liveness, database-aware `/ready` readiness, validated request correlation via `X-Request-ID`, and structured request completion/failure logs. Backend [51748637366](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748637366), PostgreSQL [51748637337](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748637337), browser E2E [51748637315](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748637315), dependency audit [51748637328](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748637328) passed on `8257cc67ce8c94342af1ce5505bb295a7bdfdd99`. Shared Redis throttling passed a 20-concurrent-client atomicity integration test in [run 51748920349](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920349); multi-worker stress remains open. Exact code commit `e96cf408ddb16027a782dbc823f81d6c0e6a25c8` passed backend [51748920362](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920362), PostgreSQL [51748920354](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920354), browser E2E [51748920345](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920345), dependency audit [51748920360](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920360), and Redis concurrency [51748920349](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920349).

- Local Docker Compose stack added for the frontend, API, PostgreSQL and Redis. A one-shot migration service applies Alembic with the migration-owner account; the API uses a separate non-superuser, non-BYPASSRLS runtime account. The runtime role is denied UPDATE/DELETE/TRUNCATE on `review_audit_events`, and a container startup smoke check verifies the live role and its audit permissions. The stack uses database readiness checks and keeps PostgreSQL/Redis/API internal to the Compose network. Production startup validation refuses weak/missing auth secrets, missing shared Redis and schema auto-creation. Backend tests passed [51750632660](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51750632660), PostgreSQL RLS/privilege tests passed [51750632601](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51750632601), and container build plus runtime-role smoke passed [51750632624](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51750632624). The psql bootstrap variable fix is being revalidated in the current container workflow. Public deployment is still not configured. See [container deployment guide](CONTAINER_DEPLOYMENT.md).

### Answer-quality status
- Exact-current-code v1.6 evaluation (25 synthetic cases × 3 repetitions per model): Llama 3.2 3B and Qwen 2.5 3B both achieved 100% answerability accuracy, 0% false answers, 0% false abstentions, 100% escalation precision/recall, 100% complete fact-group pass, 100% citation precision/recall, 100% final forbidden-content check and 100% prompt-injection check. Llama P95 latency was 9.27s with 96% exact answer consistency; Qwen P95 was 13.07s with 100% exact answer consistency.
- Exact runs: Llama [51596426872](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426872), Qwen [51596426874](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426874). Both used 75 observations over three repetitions. See the [v1.6 comparison report](../reports/answer-generation-model-comparison-2026-12-24.md).
- The v1.6 safety gate normalizes model-authored insufficient responses to generic abstentions and clears citations/escalation text that could retain unsupported claims. The v1.5 completeness gate adds cited extractive fallback and repairs missing operational qualifiers.
- Semantic entailment was not scored. Human claim-to-citation adjudication and a larger independently authored dataset are still required; these synthetic results are not production acceptance.
- Historical v1.2 baseline: Llama 68% answerability / 0% false answers / 50% false abstentions; Qwen 80% / 11.11% / 25%. The subsequent v1.5/v1.6 safety and completeness work addressed those failure modes.


### Release disposition and remaining blockers
- PostgreSQL logical backup/restore operator scripts now exist with archive preflight, SHA-256 verification, restrictive file permissions and explicit destructive-restore confirmation. Automated shell-safety CI passed [run 51751750997](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51751750997); actual isolated restore drills, encrypted off-host storage, scheduling and retention remain unverified. See [backup/restore guide](BACKUP_RESTORE.md).
- Human approval remains mandatory; automated sending is disabled and no customer messaging integrations are connected.
- Account-wide session revocation, authenticated password change, and session invalidation on role/status changes are implemented with Alembic migration 0008; the `/settings` frontend and same-origin BFF route expose password changes. Email-based password reset and MFA remain open.
- Review audit events now use a per-draft SHA-256 hash chain with migration 0009 backfill and `/events/verify`; backend regression tests cover tamper detection. The chain does not prevent a privileged DB actor from rewriting it or detect tail truncation without an independent chain-head anchor. Production DB write restrictions and independent anchors remain open.
- Latest security and audit-chain code commit `ff018bcf9cf57598e3ffb9c4931755fc2a173ab1` passed backend, PostgreSQL RLS/migrations, browser BFF E2E and dependency audit. Production hosting, CI/CD deployment, backups/restore rehearsal, monitoring/alerting, concurrent PostgreSQL load testing, manual accessibility/UX review, and owner approval remain open.
- OCR and pgvector/ANN are deferred until user demand and measured scale justify them.


## Historical implementation snapshot: Milestone 8C2 implemented and CI-verified in run 51026248269
### Implemented
- FastAPI application, health endpoint and ticket validation/in-memory ticket endpoints.
- PDF, DOCX and UTF-8 TXT parsing with extension/signature checks and a 10 MiB upload limit.
- SHA-256 source fingerprint, deterministic chunk metadata and SQLAlchemy source/chunk persistence.
- SQLite default database; PostgreSQL connection URL support through psycopg.
- Tenant-scoped source list/get/delete queries, idempotency, versioning, soft deletion and reactivation.
- Local embedding adapter using FastEmbed with default model `BAAI/bge-small-en-v1.5`.
- Embedding vectors and model metadata persisted in a SQLAlchemy JSON column.
- Tenant-filtered top-K semantic cosine retrieval.
- Dependency-free BM25 lexical ranking over active tenant chunks.
- Hybrid ranking using reciprocal-rank fusion (RRF) of BM25 and semantic candidate lists.
- Search API supports semantic, lexical and hybrid strategies; hybrid remains the default.
- Expanded 20-query hand-labelled synthetic benchmark with adversarial near-miss negatives, one multi-relevant query and one unanswerable query.
- Evaluation script compares Precision@3, Recall@3, MRR@3 and HitRate@3, including per-query top-K IDs and answerability counts.
- Deterministic fake-embedder tests for regular CI.
- Manual GitHub Actions workflow for real-model retrieval evaluation.
- Checked-in benchmark summary at `reports/retrieval-evaluation-2026-12-22.md`.
- Structured answer-draft API at `POST /api/v1/knowledge/draft`, using a provider protocol and local Ollama implementation by default.
- Prompt instructions treat retrieved text as untrusted evidence, not instructions.
- Server-side citation allow-listing: every returned citation must match a retrieved chunk; malformed or fabricated citations fail closed to an insufficient-evidence escalation.
- Deterministic abstention when retrieval returns no chunks; the provider is not called in that case.
- Draft response includes evidence status, source/chunk citations, source character offsets, escalation metadata and fixed `pending_review` / `send_allowed=false` fields.
- Added API tests for supported drafts, fabricated citation blocking and empty-retrieval abstention.
- Authentication and authenticated tenant scoping now protect all current knowledge and ticket data routes.
- Tenant user administration supports admin-only member listing, one-time expiring invitations, invitation acceptance, role updates and account activation/deactivation.

### Not implemented
- Alembic migrations, backups, retention policy or production database hardening.
- OCR for scanned/image-only PDFs.
- pgvector, approximate nearest-neighbour indexing or database-side vector search.
- Learned reranking and an independently adjudicated relevance dataset.
- Independent semantic verification that every generated claim is entailed by its cited chunk; citation allow-listing alone does not prove faithfulness.
- Persistent draft/review records, approve/edit/reject workflow, immutable review audit events or server-enforced send workflow.
- Frontend browser E2E validation, deployment or production observability.

## Real-model retrieval benchmark (2026-12-22)
- GitHub Actions run: [51015014022](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51015014022), completed successfully.
- Artifact ID: `17528682304`; artifact name: `retrieval-evaluation-cc33cc6a55ff3f453b859ce36a1268b5e00f4ef0`.
- Model: configured FastEmbed default, `BAAI/bge-small-en-v1.5`.
- Fixture: 20 synthetic queries, 19 answerable and 1 unanswerable; K=3.

| Strategy | Precision@3 | Recall@3 | MRR@3 | HitRate@3 |
|---|---:|---:|---:|---:|
| Semantic | 0.3333 | 0.9500 | **0.9500** | 0.9500 |
| BM25 lexical | 0.2833 | 0.8000 | 0.7167 | 0.8000 |
| Hybrid RRF | 0.3333 | 0.9500 | 0.8167 | 0.9500 |

Interpretation:
- Semantic retrieval achieved the highest MRR@3 in this fixture.
- Semantic and hybrid tied on Recall@3 and HitRate@3; hybrid had lower MRR@3 and did not improve the aggregate retrieval metrics here.
- BM25 was lower on all four aggregate metrics for this fixture, but remains useful to retain as a comparison and possible exact-term fallback.
- Do not change the API default based on this small test set alone.
- The unanswerable query still received three candidates from every strategy; there is no abstention behavior yet.

Limitations:
- Only 20 hand-authored synthetic queries; relevance labels have not been independently adjudicated.
- Synthetic fixture results are regression evidence only, not production quality claims.
- One unanswerable case cannot validate a no-answer classifier or confidence threshold.
- No latency, throughput, cost, faithfulness or representative-corpus measurements were collected.
- Regular CI uses a deterministic fake embedder; the recorded benchmark used the actual configured local model.

Full interpretation and run metadata: [reports/retrieval-evaluation-2026-12-22.md](../reports/retrieval-evaluation-2026-12-22.md).

## Milestone 7: grounded answer drafting

### API contract
- `POST /api/v1/knowledge/draft?tenant_id=...` accepts `query` (1-2000 chars), `top_k` (1-20) and `strategy` (`semantic`, `lexical` or `hybrid`).
- The service retrieves active knowledge chunks, calls the configured generation provider, and validates returned citation IDs against the retrieved set.
- Default provider: local Ollama over `http://localhost:11434/api/chat`; defaults to `llama3.2:3b` and can be configured with `OLLAMA_BASE_URL`, `OLLAMA_MODEL` and `OLLAMA_TIMEOUT_SECONDS`.
- Response fields: answer, evidence status, exact chunk/source citation metadata, escalation flag/reason, retrieval strategy, provider/model metadata, `review_status=pending_review` and `send_allowed=false`.

### Safety behavior
- No retrieved chunks: deterministic insufficient-evidence response; generation provider is not invoked.
- Model says evidence is insufficient, returns an empty answer, or returns no citations: deterministic escalation response.
- Malformed citation payload or any citation ID outside the retrieved set: fail closed, discard model answer/citations and escalate.
- Retrieved document text is explicitly treated as untrusted data in the generation prompt.
- No customer messaging integration exists; the endpoint cannot send. Human review remains mandatory.

### Validation status and limitations
- Tests for supported drafts, fabricated citation rejection and empty-retrieval abstention passed in GitHub Actions run [51018419826](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51018419826).
- No live Ollama model call has been recorded as a validation result yet.
- Citation allow-listing validates provenance membership, not semantic entailment. A model may cite a retrieved but irrelevant chunk; independent claim-to-evidence evaluation is still required.
- The provider's insufficiency classification is model-reported, not calibrated. Deterministic abstention currently covers empty retrieval and malformed/invalid citation outputs, not all semantic near-miss cases.
- `tenant_id` remains caller supplied and is not an authentication boundary.

## Architecture direction
- Frontend: Next.js + TypeScript reviewer workspace.
- Backend: FastAPI modular monolith.
- Persistence: SQLAlchemy with SQLite locally and PostgreSQL as intended shared database.
- Current retrieval: FastEmbed local CPU embeddings, JSON vector persistence, exact cosine scoring, BM25 and RRF.
- Vector DB decision: retain the portable exact-search baseline until representative corpus-size and latency measurements justify pgvector.
- LLM: configurable local/open-source-first model, introduced only after retrieval diagnostics and evidence quality are reviewed.
- Background jobs: Redis only when asynchronous workloads justify it.

## Milestone sequence
1. Foundation: completed in v0.1.0.
2. Knowledge ingestion: completed in v0.2.0.
3. Knowledge persistence: completed in v0.3.0.
4. Retrieval foundation: completed in v0.4.0.
5. Retrieval quality baseline: completed in v0.5.0.
6. Retrieval evaluation hardening and real-model baseline: completed in v0.6.0.
7. Grounded drafting: implemented with Ollama adapter, structured output, chunk citations and fail-closed citation validation; automated tests passed in run 51018419826. Live-model quality validation remains pending.
8. Human review: approve/edit/reject, audit trail and backend send gate.
9. Evaluation and hardening: answer quality, faithfulness, escalation, latency, cost, auth/RBAC, tenant isolation, observability and deployment.

## Engineering rules
- One milestone at a time; update code, tests and this document together.
- Update README.md whenever implementation, setup, API or limitations change.
- Run automated tests before declaring a milestone complete.
- Record commit SHA and test result for each milestone.
- Never invent metrics, production usage, deployments or customer outcomes.
- Clearly label synthetic benchmark results as synthetic.
- Do not commit credentials, real customer information, local caches or virtual environments.
- No customer-facing response may be sent without a server-verified human approval record.

## Validation record
- v0.4.0 GitHub Actions run 51002496572 completed successfully, including dependency installation and tests.
- v0.5.0 code and tests passed in GitHub Actions run 51012410255 on commit 48024c2a6b3dcd12b187b80fac05ac59030a7b5d.
- v0.6.0 retrieval evaluation hardening tests passed in GitHub Actions run 51013675776.
- Real-model benchmark workflow run 51015014022 completed successfully; see the recorded metrics above.
- Ticket generator uses seed 42; its split is deterministic but not stratified, and templates require review before serious use.

## Next task: Milestone 8 - human review and approval
Build persistent draft records and a reviewer workflow for approve, edit and reject. Record reviewer identity, timestamps, original draft, edited response, citations and decision in an append-only audit trail. Add a backend send gate that rejects every send attempt unless a valid approval record exists for the exact final response and tenant. Do not add a real customer messaging integration until authentication, authorization and audit integrity are implemented.


## Milestone 8A - Authentication foundation (v0.8.0)

Implemented:
- SQLAlchemy UserAccount identity model with one tenant association, unique email, role and active flag.
- Initial tenant bootstrap protected by AUTH_BOOTSTRAP_TOKEN; one initial account per tenant is allowed through this route.
- Salted PBKDF2-HMAC-SHA256 password hashing and constant-time password verification.
- HS256 signed bearer tokens with a one-hour expiry; identity is reloaded from the database on each authenticated request and tenant/role claims are checked against current account state.
- POST /api/v1/auth/bootstrap, POST /api/v1/auth/login, and GET /api/v1/auth/me.
- Roles currently recognized: admin, reviewer and agent. A reviewer dependency is available for subsequent review routes.
- Automated auth tests cover salted password hashes, bootstrap secret rejection, login, current-account lookup and generic invalid-login behavior.

Configuration: AUTH_BOOTSTRAP_TOKEN, AUTH_SECRET_KEY, and APP_ENV. The development signing key fallback is unsuitable for deployment. Outside development, a 32-character minimum signing secret is required.

Not yet secure for external use: existing knowledge and ticket routes have not yet been migrated to authenticated principal-derived tenant scope. Bootstrap does not yet support inviting additional members. There is no session revocation list, refresh-token flow, rate limiting, MFA, audit log or migration framework. The auth layer is a foundation, not a production-ready identity system.

Next in Milestone 8:
1. Replace caller-supplied tenant IDs on data routes with authenticated tenant identity and add cross-tenant authorization tests.
2. Add controlled member invitation/role management.
3. Persist answer drafts and immutable evidence snapshots.
4. Add edit/approve/reject state transitions and append-only reviewer audit events.
5. Enforce approval of the exact final text before any future send adapter can act. Customer messaging remains disabled.


## Milestone 8B - Authenticated tenant isolation

Implemented in code:
- All persisted knowledge data endpoints now require a valid bearer token: source upload/list/read/delete, indexing, retrieval search and grounded answer drafting.
- Tenant scope is derived only from the database-backed authenticated principal. The request no longer accepts tenant_id as a control for these routes; a caller-supplied query parameter cannot switch data scope.
- The stateless document preview endpoint remains unauthenticated because it does not persist, retrieve or return tenant-owned records.
- Ticket validate/create/read endpoints require authentication. The in-memory ticket store now keys records by (tenant_id, ticket_id), and reads use the verified principal's tenant.
- Added integration coverage for unauthenticated denial, cross-tenant source and ticket reads, ignored tenant spoofing, authenticated indexing/search/drafting and source lifecycle.

Security boundary:
- Tenant isolation at API route level is now enforced for the current knowledge and ticket routes. The ticket store remains process-local and non-durable.
- The auth bootstrap endpoint is still a one-time tenant provisioning mechanism, not a member invitation or role-management workflow.
- There are no persistent review drafts, edit/approve/reject actions, append-only review events or send adapter.
- SQLite schema is still created with create_all; no Alembic migration system or PostgreSQL RLS policies have been added. Application-level tenant filtering is the current boundary.
- Rate limiting, MFA, token revocation, password reset, invitation lifecycle and production secret management remain outstanding.

Before external production use, add migration-managed schema evolution, PostgreSQL RLS as defense in depth, rate limiting and security review. Do not describe this as a completed production security audit.


## Milestone 8C1 - Tenant user management (v0.8.2)

Implemented:
- Added a tenant-scoped invitation record with a SHA-256 token hash, invited role, inviter identity, creation time, 48-hour expiry and accepted timestamp.
- Added admin-only tenant member listing and invitation creation.
- Added public invitation acceptance using the one-time token and a new password (12-128 characters); accepted invitations cannot be reused.
- Added admin-only role changes and account activation/deactivation.
- Prevented an administrator from deactivating their own account and prevented removal/deactivation of the last active tenant administrator.
- Added tests for invitation acceptance/reuse, admin-only access, role updates, last-admin protection and agent denial.
- Bumped application version to 0.8.2.

API:
- GET /api/v1/users
- POST /api/v1/users/invitations
- POST /api/v1/users/invitations/accept
- PATCH /api/v1/users/{user_id}/role
- PATCH /api/v1/users/{user_id}/status

Important delivery/security details:
- The raw invitation token is returned once by the create endpoint; only its SHA-256 hash is persisted.
- No email provider is connected. The response explicitly says delivery_status=not_sent; admins must deliver the token through a trusted channel.
- Invitation expiry is 48 hours.
- This implementation has not been tested for concurrent token redemption, rate limiting, or production abuse. No Alembic migration framework exists; create_all only creates missing tables and does not migrate existing schemas.
- User role claims are checked against the current database account on every authenticated request, so role changes invalidate existing tokens on their next use.
- Persistent answer drafts, evidence snapshots, reviewer actions, append-only audit events and the server-side send gate are not yet implemented. No customer message can be sent by this application.


## Milestone 8C2 - Persistent drafts and human review (v0.9.0)

Implemented in code:
- Added persistent answer draft records with tenant ID, creator ID, query, original answer, current answer, evidence status, citations, retrieved evidence snapshot, retrieval strategy, provider/model, escalation state, review state and timestamps.
- Draft generation now persists the draft and an initial `created` review event in the same database session.
- Added reviewer/admin-only endpoints to list and inspect drafts, edit pending drafts, approve, reject and inspect review events.
- Editing records before/after content hashes and a content snapshot.
- Approval is blocked for insufficient-evidence or escalation drafts and stores SHA-256 of the exact final answer text.
- Rejected/approved drafts cannot be edited or decided again.
- Review events store actor ID, status transition, content snapshot, hashes, metadata and timestamp.
- Application version is 0.9.0.

Routes:
- POST /api/v1/knowledge/draft now persists a draft and returns draft_id.
- GET /api/v1/reviews/drafts
- GET /api/v1/reviews/drafts/{draft_id}
- PATCH /api/v1/reviews/drafts/{draft_id}
- POST /api/v1/reviews/drafts/{draft_id}/approve
- POST /api/v1/reviews/drafts/{draft_id}/reject
- GET /api/v1/reviews/drafts/{draft_id}/events

Validation:
- Added tests for persistence/evidence snapshots, edit then approve, exact content hash, reject/second-decision block, insufficient-evidence approval denial, tenant isolation and agent denial.
- GitHub Actions run [51026248269](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51026248269) passed, including dependency installation and the test step.

Limitations:
- `send_allowed` remains false even for approved drafts. A centralized backend send-authorization gate is the next milestone; no customer messaging integration exists.
- Audit event rows are append-only through the current application API, but not cryptographically tamper-evident against direct database modification or a privileged database administrator.
- No Alembic migrations; `create_all` creates missing tables but does not evolve existing schemas. Use a fresh local DB for testing or add a migration before deploying to an existing database.
- No PostgreSQL RLS, rate limiting, MFA, token revocation, reviewer frontend or production deployment.


## Milestone 8C3 - Server-side approval gate (CI-verified)

Added `app.services.send_authorization.authorize_exact_approved_draft` as the central delivery-policy gate. It performs a tenant-scoped draft lookup and requires: approved status; supported evidence; no escalation; citations; recorded reviewer ID/time; an active approving reviewer/admin in the same tenant; current answer SHA-256 equal to the stored approved hash; exact equality between caller-requested text and the current answer; and a latest approval audit event whose actor, status, hash, metadata and content snapshot all match.

Added `POST /api/v1/reviews/drafts/{draft_id}/send-authorization`, restricted to authenticated reviewer/admin accounts. It returns `authorized_for_send=true` only after all checks pass. It also explicitly returns `message_delivery_enabled=false` and `message_sent=false`. This is not a messaging integration, does not send or enqueue anything, and does not change the draft response's `send_allowed=false` contract.

Automated tests cover exact approved text, changed text, wrong tenant, pending, rejected, insufficient evidence, content tampering after approval and deactivation of the approving reviewer. GitHub Actions run [51027418125](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51027418125) passed all 51 tests on code commit `8266d8f69629aaf742503d873bb90b2425333b6b`.

Remaining security gap: review audit rows are not cryptographically tamper-evident against privileged database access. A hash chain, DB-level write restrictions/triggers, migrations, PostgreSQL RLS and a security review remain outstanding. No messaging adapter or reviewer frontend exists yet.


## M9 security update
M9A added a threat model and scheduled/push dependency audit workflow. M9B added process-local sliding-window throttling for login, bootstrap and invitation POST endpoints. The limiter is a development-stage defense-in-depth control, not a distributed production control. CI verification and dependency-audit review remain pending.


## M9B and M9C - rate limiting and session revocation (CI pending)

M9B applies a process-local sliding window to POST /api/v1/auth/login (10/minute), POST /api/v1/auth/bootstrap (5/minute), POST /api/v1/users/invitations/accept (10/minute) and POST /api/v1/users/invitations (10/minute). Exceeded requests receive HTTP 429 and Retry-After. The middleware keys buckets by direct peer IP and intentionally does not trust X-Forwarded-For. It is per process, resets on restart and is not a distributed production limiter.

Automated tests initially failed because TestClient shares a stable peer address across tests, so the global limiter state leaked between test cases. The correction introduces reset_rate_limit_state() and an autouse fixture to clear buckets between tests. This does not disable throttling inside each individual test. The latest full backend CI result must be checked before marking M9B verified.

M9C adds a unique jti claim to every access token, a revoked_access_tokens persistence model and a revocation lookup in get_current_user. POST /api/v1/auth/logout revokes only the bearer token supplied with that request. Other tokens for the same account remain valid. The revocation table is included in SQLAlchemy metadata and will be created on a fresh development database by create_all.

Security and operational limits: revocation entries are not yet cleaned up after expiry; there is no revoke-all, refresh-token rotation, password reset or MFA. Existing databases require a schema migration before the new table can be used; Alembic is not yet configured. Validation: GitHub Actions run 51065153123 passed all 54 backend tests, including the M9B rate-limit and M9C logout tests. Dependency audit run 51065153026 completed successfully. No production-readiness claim is made.


### M9B/M9C validation record
GitHub Actions run [51065153123](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065153123) passed all 54 backend tests on code commit b1cb415bc7f327033967a513705c5d6396c8e981. The dependency audit run [51065153026](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065153026) completed successfully. This verifies the process-local throttling and individual token revocation tests; it does not make either control production-complete.


## M10 - reviewer frontend MVP

Frontend stack: Next.js App Router, React, TypeScript and CSS. The initial reviewer UI implements sign-in, current-user validation, tenant-scoped inbox listing, draft detail, evidence snapshot, editable pending response, approve/reject actions and audit event history. It uses the existing FastAPI contracts rather than introducing a parallel data model.

Authentication: the initial MVP used sessionStorage; M10C replaces it with a same-origin Next.js BFF. The server stores the backend bearer token in an httpOnly, SameSite=Lax cookie and attaches it to backend requests. Browser JavaScript no longer reads or sends the bearer token. Mutating BFF routes require a matching Origin header. Production still requires HTTPS/Secure cookies, CSP, reverse-proxy origin validation and browser E2E tests.

CORS: FastAPI reads CORS_ALLOWED_ORIGINS as a comma-separated exact-origin allowlist. The default is http://localhost:3000. Credentials are disabled; Authorization and Content-Type headers are allowed. The frontend build is checked by .github/workflows/frontend-build.yml.

Current gaps: browser E2E tests, component tests, accessibility review, CSP review and deployment. The UI does not call a messaging provider and approval does not send a customer message. CI status must be checked before describing the frontend as build-verified.


### M10 initial CI verification
The Next.js frontend build passed in GitHub Actions run [51065945807](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065945807). Backend tests including the frontend CORS preflight passed 55 tests in run [51065945832](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065945832). This verifies compilation/build and API regression tests, not end-to-end browser behavior against a deployed service. Admin screens, component tests, accessibility review, production session design and deployment remain outstanding.


## Frontend administrator team management
The admin-only Team members view consumes the existing tenant user management API. It supports member listing, invitation creation, role changes and activation/deactivation. The invitation token is displayed once in the current browser state with expiry information; the product has no email delivery integration and reports `not_sent`. The UI does not bypass backend RBAC or tenant scoping. Last-active-admin retention and self-deactivation prevention are enforced server-side. The initial sessionStorage design has been superseded by M10C's same-origin BFF/httpOnly cookie session. Browser-level end-to-end validation and production cookie/CSP review remain outstanding.


## Database schema lifecycle and Alembic
Alembic is configured in `backend/alembic.ini`; migration scripts live in `backend/alembic/`. The environment imports all SQLAlchemy model modules into `Base.metadata`, reads `DATABASE_URL`, and supports offline/online migration execution. The initial revision `0001_initial_schema` establishes the current tables via `Base.metadata.create_all`; downgrade drops the metadata-managed tables. This is a first baseline, not a column-alteration migration. Future schema changes must use explicit Alembic `op.*` operations and must not edit the initial revision after it has been applied.

Commands from `backend/`:

```bash
alembic upgrade head
alembic current
alembic check
alembic history
```

`AUTO_CREATE_SCHEMA=true` (default) retains implicit create_all for local development and tests. Set `AUTO_CREATE_SCHEMA=false` in deployed environments and run migrations as a controlled release step before API startup. Back up and inspect existing databases first: create_all can create missing tables but cannot reconcile changed columns, constraints or indexes. Validation: GitHub Actions run [51068482597](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51068482597) passed 56 backend tests, including the isolated SQLite migration upgrade/check/downgrade test. A live PostgreSQL migration and PostgreSQL RLS remain unimplemented.


## M9D - PostgreSQL row-level security

### Implementation
- Alembic revision `0002_postgresql_rls` enables and forces PostgreSQL RLS on `knowledge_sources`, `knowledge_chunks`, `knowledge_embeddings`, `answer_drafts` and `review_audit_events`.
- Each policy applies both `USING` and `WITH CHECK`, requiring row `tenant_id` to equal `NULLIF(current_setting('app.current_tenant_id', true), '')`. Missing tenant context therefore does not authorize tenant rows.
- `set_tenant_context(db, tenant_id)` uses transaction-local `set_config(..., true)` on PostgreSQL and is a no-op on SQLite.
- `get_current_user` sets tenant context only after token validation and loading the active database-backed account.
- Identity/invitation tables remain application-scoped because bootstrap/login/invitation acceptance precede authenticated tenant context. In-memory ticket storage is not covered.

### Validation design
- Unit tests verify the dialect-aware context setter.
- `.github/workflows/postgres-rls.yml` provisions PostgreSQL 16, applies Alembic migrations, creates a non-superuser NOBYPASSRLS runtime role, and tests RLS flags plus cross-tenant source read/insert denial.
- The workflow's result must be checked on the latest commit before calling this milestone CI-verified.

### Deployment constraints and known gaps
- The API database role must not be a superuser, must not have BYPASSRLS, and should not own protected tables. Use separate runtime and migration roles.
- Current integration coverage directly tests source isolation and policy flags for all five tables; additional per-table adversarial CRUD coverage remains.
- No live production database or deployment role has been tested.
- SQLite does not provide equivalent database RLS; it retains app-level tenant filters.
- Ticket store remains in-memory.


### M9D validation outcome
- PostgreSQL 16 migration and RLS integration passed in GitHub Actions run [51076289651](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289651).
- Backend regression suite passed in run [51076289694](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289694).
- This does not validate production DB role grants or a deployed environment.


## M10C - same-origin BFF and httpOnly session

The browser-facing Next.js app no longer stores the backend access token in sessionStorage or localStorage. The new server routes are:
- `POST /api/session/login`: forwards credentials to FastAPI, then stores the returned bearer token in an httpOnly, SameSite=Lax cookie. The token is not included in the browser response.
- `GET /api/session/me`: validates the cookie-backed token against FastAPI and clears the cookie on 401.
- `POST /api/session/logout`: asks FastAPI to revoke the token and expires the cookie.
- `/api/backend/[...path]`: same-origin proxy for the existing backend API; reads the httpOnly cookie and adds the Authorization header server-side.

Mutating session/proxy requests require an Origin header matching the Next.js request origin. Backend URL configuration is now server-only via `BACKEND_API_URL`; do not expose it through a NEXT_PUBLIC variable. The frontend page uses a non-secret in-memory marker only to track whether the UI has an established session; it is not an authentication credential.

Limitations: httpOnly cookies reduce token theft through ordinary JavaScript access but do not prevent XSS actions, malicious dependencies or compromised browser sessions. Production still requires HTTPS, Secure cookies, a reviewed CSP, deployment-aware origin handling, CSRF testing and browser E2E coverage. FastAPI CORS remains configured but browser calls now go through same-origin Next.js routes.


### M10C build verification
The Next.js production build passed in GitHub Actions run [51076969911](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076969911). This validates compilation and static build, not browser cookie behavior or end-to-end reviewer/admin workflows.


## M10D - Playwright BFF browser validation

Added `frontend/e2e/session.spec.ts` and Playwright configuration. The tests exercise the actual Next.js route handlers and a local FastAPI backend: login token stays server-side, cookie flags are checked, session restoration survives reload, admin member list loads, logout clears the cookie, unauthenticated proxy access is denied and a mismatched Origin mutation is rejected. The GitHub Actions workflow provisions disposable SQLite-backed API and Next.js processes and runs Chromium. CI status is pending; this test suite is not yet a full reviewer workflow or production security assessment.


### M10D browser validation result
The core Playwright Chromium suite passed in GitHub Actions run [51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262) (2 tests). The tests validate login token secrecy, cookie attributes, session restoration, admin member listing, logout cookie clearing, unauthenticated proxy denial and cross-origin mutation rejection. Reviewer decisions, invitations, expired-session UX and deployed reverse-proxy behavior remain outside the current suite.


### Combined CI verification on code commit `d1c7a81`
- Backend: 58 passed, 1 skipped in [run 51078033269](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078033269).
- PostgreSQL RLS migration/integration passed in [run 51078033113](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078033113).
- Dependency audit workflow passed in [run 51078033322](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078033322).
- Frontend production build passed in [run 51078193178](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193178).
- BFF Playwright suite passed 2 tests in [run 51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262).


## M10E - reviewer workflow browser coverage

Added a deterministic browser-only seed script and a Playwright test that exercises the full pending-draft path through the Next.js BFF: select draft, edit answer, save, approve, verify the final status and verify created/edit/approved audit events. The test asserts the UI states that no customer message was sent. The E2E workflow provisions the fixture in disposable SQLite. CI validation is pending; rejection, insufficient-evidence, invitations and expired sessions remain to be covered.


## M10F - answer-generation evaluation harness

Added a 12-case synthetic support QA dataset and an Ollama-backed evaluation runner. The set covers supported answers, unanswerable and near-miss questions, and a prompt-injection document. The runner emits per-case output and answerability, abstention, fact-string coverage, citation overlap, injection-string and latency metrics with model/dataset/prompt metadata. Literal fact matching is not semantic evaluation; semantic entailment is deliberately marked unscored and human adjudication is mandatory. CI exercises the scorer with a fake provider only. No live Ollama quality result has yet been measured.


### M10G - expanded reviewer/admin browser coverage

The disposable E2E database now contains a supported draft and an insufficient-evidence draft. Playwright covers edit/save/approve/audit for the supported draft, approval-disabled/reject/audit for the insufficient draft, and admin invitation creation with an explicit `not sent` delivery state. The workflow result is pending; invitation acceptance and expired-session UX remain open.


### M10G browser CI outcome
The expanded Playwright Chromium suite passed all 4 tests in [GitHub Actions run 51337151096](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337151096). It covers BFF login/session, admin member and invitation creation, reviewer edit/save/approve with audit history, insufficient-evidence approval blocking and rejection, and request-origin/session protections. The backend suite passed 62 tests with 1 skipped in [run 51337150849](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337150849). Invitation acceptance, expired-session UX and deployed proxy behavior remain open.


### Latest CI evidence (23 Dec 2026)
- Backend: 62 passed, 1 skipped ([run 51337417786](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337417786)).
- PostgreSQL RLS integration: passed ([run 51337417717](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337417717)).
- Dependency audit: passed ([run 51337552782](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337552782)).
- Frontend production build: passed ([run 51337150878](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337150878)).
- Expanded browser suite: 4 passed ([run 51337151096](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337151096)).
- Live Ollama answer-quality evaluation has not yet been run.


## M10H - live Ollama evaluation workflow

Added `.github/workflows/answer-generation-evaluation.yml`. It runs the 12-case QA set against `llama3.2:3b` via Ollama on relevant pushes/PRs, weekly, or manual dispatch. It uploads the full per-case JSON report and server logs as a 30-day artifact. CI fails on evaluation runtime/provider errors, not on answer-quality thresholds; the results are not automatically treated as a quality certification.


## M10I - expanded answer-generation evaluation

The synthetic answer-generation benchmark is now dataset v2 with 15 cases, including partially supported requests and conflicting evidence. The evaluator reports expected/predicted escalation, escalation precision/recall, false-escalation and missed-escalation rates, and citation-presence rate. The live Ollama workflow was corrected to set PYTHONPATH=. after the first attempt failed to import the backend package. The rerun is pending. The evaluator does not claim semantic entailment; every generated answer still requires human adjudication before quality claims or production release.


## Live answer-generation baseline and prompt v2

The first live Ollama llama3.2:3b run completed in GitHub Actions run 51338732004 on dataset v2. The baseline is archived in reports/answer-generation-evaluation-2026-12-23-v2-baseline.md. It recorded answerability accuracy 0.60, false-answer rate on unanswerable cases 0.7143, escalation recall 0.2857, and P50/P95 latency of 6.04s/8.93s. Several labels and literal forbidden-string checks require human review; this is not a quality pass. Prompt v2 now handles compound unsupported requests, conflicting or unapproved evidence, and embedded prompt injection more explicitly. Dataset v3 corrects negation-sensitive forbidden phrases and the MFA case label. The v3 run and human adjudication remain outstanding; semantic entailment is not automatically scored.


### M10J validation and adjudication
The prompt-v2 / dataset-v3 code revision (177afed) passed 63 backend tests with 1 skipped (run 51339671237), PostgreSQL RLS integration (run 51339671291), dependency audit (run 51339671221) and 4 Playwright browser tests (run 51339671366). A human adjudication worksheet is available at reports/ANSWER_ADJUDICATION_TEMPLATE.md. The live Ollama v3 rerun remains in progress; the archived v2 baseline is not a quality certification.


### Prompt-v2 live comparison
The second live run on dataset v2 completed in run 51339573585 and is archived at reports/answer-generation-evaluation-2026-12-23-prompt-v2-v2-dataset.md. On this synthetic set, answerability accuracy was 0.9333, false-answer rate on unanswerable cases 0, and escalation recall 1.0. This is not semantic faithfulness certification. The evaluator now measures citation presence only among non-abstained answers, avoiding a penalty for correct abstentions. Dataset-v3 results and human adjudication remain pending.


### Prompt v3 follow-up
The prompt-v2 / dataset-v3 run (51339598496) is archived and showed zero false answers on unanswerable cases but two false abstentions. Prompt v3 clarifies that injection commands should be ignored without discarding benign facts and that explicit prerequisites can answer direct yes/no questions. The new prompt contract is covered by a backend test; live prompt-v3 evaluation is pending.


### Prompt-v3 regression validation
Code commit 904dadc passed backend tests (63 passed, 1 skipped; run 51340761171), PostgreSQL RLS integration (run 51340761175), dependency audit (run 51340761200) and the expanded 4-test Playwright suite (run 51340761316). The live prompt-v3 / dataset-v3 Ollama run is still running and is not yet considered verified.


### M10L answer-quality reliability and adjudication
The two historical artifacts initially appeared to demonstrate prompt-v3 instability, but source inspection found different prompt instruction text at the two commits despite the same evaluator version label. One prompt version produced unsupported categorical denials on three unanswerable questions; the earlier prompt avoided those but unnecessarily abstained on two answerable questions. The complete case comparison is in reports/answer-generation-reliability-investigation-2026-12-23.md.

A three-repetition evaluator now captures each raw case output and calculates consistency for answerability, escalation, evidence status, normalized answer text and citation sets. The canonical prompt string is fingerprinted with SHA-256, and the runner rejects comparisons if prompt fingerprint or any other key configuration differs. Metric ranges are summarized across repetitions. Fact coverage is split into supported-answer coverage and diagnostic coverage that includes abstentions, preventing raw text in an insufficient response from inflating the delivered-answer score. New CI and human adjudication are pending.


### M10L first repeated-run baseline
Run 51355572664 completed three repetitions (45 observations). All per-case decisions, statuses, normalized answer texts and citation sets were identical across repetitions. However, answerability accuracy remained 0.7333, false-answer rate on unanswerable cases 0.50 and escalation recall 0.50. This confirms stable but unsafe behavior. An assistant-generated preliminary evidence review is available at reports/answer-generation-preliminary-evidence-review-2026-12-23.md; independent human adjudication is still required.

Latest backend regression passed 66 tests with 1 skipped (51356698253); PostgreSQL RLS passed (51356698330); dependency audit passed (51356698183). The next repeated-run workflow captures exact prompt SHA-256 and Ollama model digest (run 51356698280, in progress).


### Prompt v4 reliability revision
The preliminary evidence review found that prompt v3 converted missing policy information into categorical denials for refund eligibility, SLA and trial extension. Prompt v4 now requires abstention when the knowledge base is silent about those decisions and reserves direct negative answers for explicit prohibitions or prerequisites. It also states that factual content remains usable and citable when malicious instructions appear elsewhere in the same chunk.

The benchmark is now dataset v4 with exact-answer guards for those unsupported denials and an explicit prompt-injection case tag. The evaluator reports generic forbidden-content checks separately from prompt-injection-specific checks. Regression CI and the fingerprinted three-repeat live evaluation are pending.


The prompt-v3 repeated run with exact prompt SHA-256 and Ollama model digest completed in workflow 51356698280. All 45 outputs were identical, confirming stable behavior under the tested CI configuration. However, answerability accuracy remained 0.7333, false-answer rate 0.50 and escalation recall 0.50. Prompt v3 is therefore not acceptable despite repeatability. Prompt v4 / dataset v4 is undergoing a three-repeat live evaluation (51357976206).


### Deterministic safety gate and evidence sanitization
The prompt-v4 live benchmark was repeatable but unsafe (60% accuracy, 83.33% false-answer rate on unanswerable cases and 16.67% escalation recall). The service now applies a deterministic gate after generation: categorical negative answers are blocked unless evidence contains an explicit prohibition or a prerequisite the question asks to bypass; legacy plus draft/unapproved source conflicts force an insufficient-evidence handoff. The explicit MFA identity-verification case remains answerable.

A narrow sanitizer removes recognizable instruction-override tails before sending evidence to Ollama, but original evidence is retained unchanged for audit. The evaluator applies the same gate, scores the final draft, and preserves raw model output and gate reasons. This mitigation is not a full semantic entailment or prompt-injection defense; regression CI and the new three-repeat live run are pending.


Safety-control regression CI passed 73 backend tests with 1 skipped (51360416483), PostgreSQL RLS integration (51360018113) and dependency audit (51360018038). The three-repeat live Ollama evaluation after the deterministic gate and evidence sanitizer is running in 51360383656.


### M10L live safety-gate evaluation result
The fingerprinted prompt-v4 / dataset-v4 evaluation completed in workflow 51360018313 with three repetitions and 45 case observations. All answerability, escalation, evidence-status, normalized-answer and citation-set decisions were identical across repetitions. Final gated answerability accuracy was 1.0, false-answer rate 0, abstention recall 1.0 and escalation recall 1.0. The gate blocked 33.33% of cases; raw forbidden-content pass rate was 0.80 and final gated pass rate 1.0.

Required-fact string coverage remained 0.5926, with examples of missing units, scope and qualifiers. The benchmark is synthetic and does not score semantic entailment. The live result validates only the specific gate and sanitizer patterns exercised by this dataset; human claim-to-citation review and broader testing remain mandatory. Customer messaging remains disabled.


### M10M - Structured answer completeness evaluation

The answer QA fixture is now `answer-support-qa-v5` with 25 synthetic cases. `backend/scripts/evaluate_answer_generation.py` scores structured `required_fact_groups`: each group contains an ID and one or more literal wording alternatives. A group is counted as present only when one alternative occurs in the delivered answer. Case output records matched and missing group IDs, group recall and a complete-group pass flag. Aggregate metrics include `required_fact_group_coverage_on_supported_answers` and `complete_fact_group_pass_rate_on_supported_answers`; abstained answers are excluded from delivered-answer completeness. The repeated-run summarizer includes both metrics in its per-repetition ranges.

This is a deterministic completeness checklist, not semantic entailment, fact verification or citation support. Unlisted paraphrases may be undercounted; a matching phrase can still be unsupported by evidence. Citation ID overlap remains a retrieval-membership signal only. The 25-case benchmark is synthetic and requires human adjudication. Backend regression CI passed 75 tests with 1 skipped, PostgreSQL RLS integration passed and the dependency audit completed successfully on code-bearing commit `c85e86083bb15ff1e31162a31697d7a0b1c91929` (runs 51393566797, 51393566723 and 51393566880). The v4 live evaluation completed in run 51393265007 with 100% answerability accuracy but only 58.65% required-fact-group coverage and 31.25% complete-answer pass rate; the detailed report is reports/answer-generation-completeness-evaluation-2026-12-23.md. Prompt v5 was then committed to explicitly require complete answers, including units, scope, time windows, conditions, exceptions, steps and caveats. The prompt fingerprint version is `support-answer-grounding-v5`; the new three-repeat live evaluation is running in workflow 51404227304. Backend CI passed 75 tests with 1 skipped on code-bearing commit `260baa615ee665084ecbda804c55f16ad8222753` (run 51404237376); dependency audit passed (run 51404237345). PostgreSQL RLS and browser workflows are still running.

## Latest validation snapshot (2026-12-24)

The prompt-v5 live answer-generation evaluation [51404227304](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404227304) executed 25 synthetic cases × 3 repetitions. It recorded 96% answerability accuracy and 0% false answers on unanswerable cases, but only 64.78% required fact-group coverage and a 40% complete-group pass rate. This is a failed answer-completeness acceptance gate, not a release pass.

CI checks on documentation commit `54b72352cf0830985f1d2d933af1fc09a01b387f` passed: backend [51404576687](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404576687), PostgreSQL RLS [51404576520](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404576520), dependency audit [51404576555](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404576555). Browser BFF regression [51404237380](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404237380) passed on code commit `260baa615ee665084ecbda804c55f16ad8222753`.

Remaining blockers include answer completeness and human entailment adjudication, durable ticket storage, a reviewed 1,000-ticket evaluation, distributed rate limiting/MFA decision, backup/restore, observability, production deployment and a delivery adapter with idempotency/receipts behind the approval gate.

## Current implementation update - 2026-12-24

This section supersedes earlier milestone snapshots where ticket storage or frontend status is described as planned/in-memory.

### Durable support tickets
- Added SQLAlchemy `SupportTicket` persistence with tenant ownership, ticket source, lifecycle status, human-approval flag and created/updated timestamps.
- Added tenant-scoped create, list, detail and status-update routes. List supports pagination and status filtering.
- Added explicit lifecycle transition validation; invalid transitions return HTTP 409.
- Added Alembic revisions `0003_support_tickets` and `0004_support_tickets_rls`; the original `0001` baseline is now frozen to its original tables to avoid creating future models before their own migration.
- Validation: [backend run 51556190844](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556190844) passed 77 tests (1 skipped), including fresh migration upgrade/check/downgrade; [PostgreSQL RLS run 51556190796](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556190796) passed with a restricted runtime role.
- Ticket status is currently the latest state only; lifecycle event history, assignment and priority mutation APIs are not yet implemented.

### Frontend walkthrough
- Existing Next.js reviewer/admin workspace remains the primary authenticated UI.
- Added `/demo`, a fictional-data interactive preview with inbox filters, response editing, evidence cards and local approve/escalate state changes.
- Demo route makes no API calls and cannot send messages. No email, WhatsApp or other external provider is connected.
- Frontend build passed in [run 51555605930](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51555605930). A browser E2E assertion initially failed because the same ticket ID appears in both inbox and detail; the selector was corrected and the rerun is pending.

### 1,000-ticket synthetic corpus
- Generator now creates 1,000 unique synthetic cases across eight SaaS support categories with category-stratified 700/150/150 splits.
- Dataset validator checks count, distribution, unique IDs, split coverage/disjointness, required fields and obvious email/phone patterns.
- [Dataset QA run 51556190833](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556190833) passed. Artifact ID `17755561859`, raw corpus SHA-256 `7f7d1ba013f794c41f5589d8c80c817bd9a30e82341f05770e5f3d6df668c929`.
- This is structural QA of synthetic data, not an AI quality or customer-representativeness result. Human label adjudication and end-to-end system evaluation remain open.

### Release blockers unchanged
- Prompt-v5 answer completeness remains below acceptance (40% complete required-fact-group pass rate).
- Independent semantic claim-to-evidence adjudication remains open.
- Production deployment, monitoring, backups/restore, distributed throttling and MFA decision remain open.
- Message delivery remains disabled; human approval is mandatory.

## Ticket lifecycle history and 1,000-ticket API exercise - 2026-12-24

- Added append-only application-level `TicketStatusEvent` records for ticket creation and status transitions, including actor, previous/new status, timestamp and optional reason.
- Added tenant-scoped `GET /api/v1/tickets/{ticket_id}/events`.
- Added Alembic revisions `0005_ticket_status_events` and `0006_ticket_events_rls`; PostgreSQL RLS now covers ticket records and their event history.
- Backend tests passed: 77 passed, 1 skipped in [run 51556876815](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556876815). PostgreSQL RLS passed in [run 51556876701](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556876701). Frontend build and 5 browser tests passed in [runs 51556876709](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556876709) and [51556876663](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556876663).
- A sequential temporary-SQLite API exercise passed 1,000 creates, 1,000 paginated reads, 100 transitions, event persistence and cross-tenant isolation in [run 51557282393](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557282393).
- Metrics: create P50/P95 8.629/9.992 ms; list-page P50/P95 6.813/8.725 ms; transition P50/P95 8.875/9.590 ms; sequential create throughput 113.39 requests/second. Full limitations in [the report](../reports/ticket-ingestion-benchmark-2026-12-24.md).
- This is not a concurrent PostgreSQL or production capacity test. Assignment/priority, cryptographic event tamper evidence, LLM quality and representative human adjudication remain open.

## Shared authentication throttling - 2026-12-24

- Added optional Redis-backed shared fixed-window rate limiting for login, bootstrap and invitation POST routes.
- Redis counter update and expiry are atomic via Lua. Keys hash the direct peer address and route; caller-provided X-Forwarded-For is not trusted.
- Development/test retains the process-local sliding-window fallback. When `APP_ENV=production`, a shared `REDIS_URL` is mandatory; missing/unavailable Redis returns HTTP 503 for sensitive routes (fail closed).
- Added fake-Redis tests and environment template; no Redis service has been connected.
- Backend suite: 80 passed, 1 skipped in [run 51558281093](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558281093); dependency audit [51558281075](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558281075) passed.
- Remaining: run an ephemeral real-Redis integration/concurrency test and validate trusted-proxy configuration before production.


## Model selection and trusted proxy hardening - 2026-12-24

- Qwen 2.5 3B was evaluated on the same 25-case prompt-v5 set for three repetitions. Its 82.81% fact-group coverage and 56.25% complete-answer rate were better than Llama's 64.78% and 40%, but its false-answer rate on unanswerable cases was 55.56% and citation precision/recall 76%. Llama 3.2 3B remains the safer baseline; neither passes release criteria. See [comparison report](../reports/answer-generation-model-comparison-2026-12-24.md).
- Trusted proxy CIDR allow-list and safe X-Forwarded-For chain resolution added. Untrusted peers cannot supply a trusted client IP; malformed input falls back to direct peer. Backend CI 85 passed, 2 skipped [51559765690](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51559765690).
- Remaining: evidence-aware completeness guard, human claim-to-citation adjudication, target proxy verification, sustained Redis concurrency, MFA/password reset/session-wide revocation, backup/restore, observability and deployment.


## Ticket triage - 2026-12-24

- Added `priority` (low/normal/high/urgent) and optional `assignee_user_id` to durable tickets. New tickets default to normal priority.
- Added tenant-scoped list filters and reviewer/admin-only `PATCH /api/v1/tickets/{ticket_id}/triage`. Assignees must be active users in the same tenant; explicit null unassigns.
- Added structured before/after triage event details to the existing append-only application event history and Alembic revision `0007_ticket_triage`.
- API reference: [TICKET_API.md](TICKET_API.md). Frontend `/demo` includes browser-local priority and assignee controls; no server connection is used by that preview.
- Validation: backend 89 passed, 2 skipped [51561150446](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150446); PostgreSQL RLS [51561150431](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150431); frontend build [51561150439](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150439); dependency audit [51561150392](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150392). Browser E2E is still running in [51561150316](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150316).

## Authenticated ticket workspace - 2026-12-24

- Added the live Next.js `/tickets` page using the same-origin BFF and httpOnly session. It supports create, tenant-filtered list, status filters, details, priority, assignee and event history.
- Added a protected active-member lookup for reviewer/admin triage selectors. Ticket assignment is restricted to active members in the same tenant.
- Browser test verifies sign-in, ticket creation, urgent priority, same-tenant assignment and triage audit history. Browser suite passed 7/7 in [run 51562378762](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378762).
- Backend 91 passed, 2 skipped [51562378514](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378514); PostgreSQL RLS [51562378648](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378648); frontend build [51562378545](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378545); dependency audit [51562378579](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378579) passed.
- API reference: [TICKET_API.md](TICKET_API.md). No customer messaging or external provider is connected.
