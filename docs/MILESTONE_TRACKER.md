# Project Milestone Tracker

This is the canonical checklist for what is implemented, what has passed automated validation, and what remains. It is intentionally separate from the narrative engineering master document so progress can be reviewed as a checklist.

**Repository:** https://github.com/Umakshi12/ai-support-intelligence  
**Current application version:** 0.9.0  
**Current stage:** Core engineering MVP and reviewer/admin frontend are implemented. See the [Final Project Handoff](FINAL_PROJECT_HANDOFF.md) for the owner action list and consolidated release gates. Exact-current-code v1.6 synthetic evaluations (25 cases × 3 repetitions/model) achieved 100% answerability, zero false answers/abstentions, 100% complete fact-group pass, 100% citation precision/recall and 100% final forbidden-content/prompt-injection checks for both models. Llama 3.2 3B: P95 9.27s, exact answer consistency 96%, required-fact coverage 92.19%; Qwen 2.5 3B: P95 13.07s, exact answer consistency 100%, required-fact coverage 93.75%. Human claim-to-citation adjudication and semantic-entailment evaluation remain open. See the [v1.6 model comparison report](../reports/answer-generation-model-comparison-2026-12-24.md) and [adjudication worksheet](../reports/ANSWER_ADJUDICATION_TEMPLATE.md). Llama [51596426872](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426872), Qwen [51596426874](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426874). Latest backend suite passed [51746095613](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095613); PostgreSQL RLS/migrations passed [51746095687](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095687); browser BFF E2E passed [51746095596](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095596); dependency audit passed [51746095527](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095527). Production deployment, scheduled encrypted off-host backups and a real restore drill (operator scripts and CI safety checks passed in [run 51751750997](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51751750997); see [backup/restore guide](BACKUP_RESTORE.md)), external observability/alerting, email-based password reset/MFA, independent audit-chain anchoring, concurrent PostgreSQL load testing, representative real-ticket evaluation and owner approval remain open. Local Compose now provisions a separate non-superuser runtime DB role and denies it UPDATE/DELETE/TRUNCATE on review audit events; container smoke and PostgreSQL privilege/RLS tests passed in runs 51750632624 and 51750632601. Target-host DB grants and deployment review remain open. Application observability foundations (`/ready`, `X-Request-ID`, structured request logs) are implemented and CI-verified on commit `8257cc6`. Shared Redis throttling's concurrent-client atomicity test also passed [run 51748920349](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920349); multi-worker deployment stress remains open. Latest code commit `e96cf408ddb16027a782dbc823f81d6c0e6a25c8` passed backend [51748920362](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920362), PostgreSQL [51748920354](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920354), browser E2E [51748920345](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920345), dependency audit [51748920360](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920360), and Redis concurrency [51748920349](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920349). Human approval is mandatory; customer messaging remains disabled. Application version remains 0.9.0.
**Status key:** [x] implemented and CI-verified · [~] implemented but validation pending or historical evidence only · [ ] not implemented

## At-a-glance

| Area | Status | Notes |
|---|---|---|
| Ticket API and synthetic data foundation | [x] | Durable SQLAlchemy persistence, tenant-scoped create/list/read, validated status transitions and append-only event history; 77 backend tests passed (1 skipped) in run 51556876815; PostgreSQL RLS passed in run 51556876701 |
| Document ingestion and knowledge lifecycle | [x] | PDF, DOCX, TXT; SQLAlchemy persistence |
| Retrieval and benchmark | [x] | Semantic, BM25, hybrid; synthetic 20-query benchmark |
| Grounded AI draft generation | [~] | Latest exact-current-code v1.6 synthetic runs (25 cases × 3 repetitions/model): both models 100% answerability, zero false answers/abstentions, 100% complete fact-group pass and 100% citation precision/recall. Final forbidden-content and prompt-injection checks also 100%. Llama P95 9.27s; Qwen 13.07s. Automated benchmark passed; semantic entailment, human claim-to-citation adjudication and representative cases remain release blockers. |
| Authentication and tenant isolation | [~] | Tenant-scoped bearer auth, individual/all-session logout, password change, and session invalidation on role/status changes implemented; production startup now fails closed without a strong auth secret, shared Redis and disabled schema auto-creation. Email password reset/MFA and deployment session hardening remain. Latest production-guard code commit `6df4f9287b1b86dd39769e7d64c15d5118dda18b` passed backend [51749656344](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656344), PostgreSQL [51749656353](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656353), browser E2E [51749656360](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656360), dependency audit [51749656346](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656346), and container build [51749656356](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656356). Latest backend, PostgreSQL RLS, frontend build, browser BFF and dependency audit checks passed on [commit 2e7fde6](https://github.com/Umakshi12/ai-support-intelligence/commit/2e7fde6b6a0dcdaf780f1cdac16432f67414f11d). |
| Tenant user administration | [x] | One-time invitation, role changes, account status |
| Persistent drafts and evidence snapshots | [x] | CI-verified in run 51026248269 |
| Human edit/approve/reject workflow | [x] | CI-verified in run 51026248269 |
| Review audit history | [~] | Per-draft SHA-256 hash chain and `/events/verify` are implemented and CI-verified. Added a signed external chain-head anchor export/verification utility and unit-test workflow; focused unit-test CI passed in [run 51810683623](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51810683623). Independent signer/storage provisioning, read-only cross-tenant DB access and a real tail-deletion drill remain open. See [audit anchoring guide](AUDIT_ANCHORING.md). |
| Exact-content approval / send authorization | [x] | Central gate and API CI-verified in run 51027418125; delivery remains disabled |
| Frontend reviewer/admin workspace | [~] | Reviewer/admin MVP, same-origin BFF/httpOnly-cookie sessions and responsive account-security/password-change page implemented; browser BFF suite passed on code commit `260baa615ee665084ecbda804c55f16ad8222753` (run 51404237380); deployment hardening remains |
| Production database migrations and RLS | [x] | Fresh Alembic upgrade/check/downgrade and RLS for support tickets/events passed in runs 51556876815 and 51556876701; production DB role/grant review and backup-based upgrade rehearsal remain |
| Application observability foundation | [~] | Database-aware `/ready`, validated `X-Request-ID` correlation, structured request logs and opt-in Prometheus request/latency metrics (`/metrics` disabled by default); backend endpoint tests passed in [run 51810751598](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51810751598); managed scraping, dashboards, alerts, tracing and incident response remain open. See [observability guide](OBSERVABILITY.md). backend, PostgreSQL RLS, browser BFF E2E and dependency audit passed on commit `8257cc6` (runs 51748637366, 51748637337, 51748637315, 51748637328) |
| Local container stack | [x] | One-shot migration service uses the owner account; API uses a separate non-superuser, non-BYPASSRLS runtime account. Runtime audit-table UPDATE/DELETE/TRUNCATE denied. Compose config, image builds and full stack startup/role smoke passed [run 51750710581](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51750710581). Public production hosting remains not provisioned |
| Production deployment/operations | [~] | External metrics/traces/alerts, hosting, CI/CD, backups/restore and runbooks remain |
| Messaging integrations | [ ] | No customer messages are sent |
| Threat model | [~] | M9A baseline documented; review and technical controls remain |
| Dependency vulnerability audit | [x] | Latest dependency audit passed in [run 51750981770](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51750981770); findings still require manual review |

## Milestone-by-milestone checklist

### M1 - Foundation v0.1.0
- [x] FastAPI application foundation.
- [x] Ticket schemas, validation and create/read API.
- [x] Initial in-memory ticket store (superseded by M10N durable persistence).
- [x] Synthetic ticket generator and initial tests.
- [x] GitHub Actions workflow.
- Validation note: initial local test run was reported; do not treat it as a current production or deployment validation.

### M2 - Knowledge ingestion preview v0.2.0
- [x] PDF, DOCX and UTF-8 TXT parsing.
- [x] Upload extension/signature validation and size limits.
- [x] DOCX archive safety checks.
- [x] Deterministic chunking with offsets and source fingerprint.
- [x] Preview API that does not persist the upload.
- [ ] OCR and image-only PDF extraction.

### M3 - Knowledge persistence and lifecycle v0.3.0
- [x] SQLAlchemy knowledge source and chunk records.
- [x] SQLite default and PostgreSQL connection support.
- [x] Duplicate detection, source versioning, soft delete/reactivation.
- [x] Tenant-scoped repository operations.
- [x] Alembic initial schema baseline and versioned PostgreSQL RLS revision added; baseline uses metadata.create_all and does not repair arbitrary schema drift.

### M4 - Retrieval foundation v0.4.0
- [x] Local FastEmbed model integration.
- [x] Persisted JSON embeddings.
- [x] Tenant-filtered exact cosine top-K retrieval.
- [x] Deterministic fake embedder for CI.
- [ ] pgvector / approximate nearest-neighbour search.
- Validation: historical GitHub Actions run 51002496572 passed.

### M5 - Retrieval quality baseline v0.5.0
- [x] BM25 lexical retrieval.
- [x] Semantic retrieval.
- [x] Hybrid reciprocal-rank fusion.
- [x] Retrieval evaluator and synthetic fixture.
- Validation: historical GitHub Actions run 51012410255 passed.

### M6 - Retrieval evaluation hardening v0.6.0
- [x] 20 hand-authored synthetic queries with hard negatives.
- [x] Precision@K, Recall@K, MRR@K and HitRate@K.
- [x] Multi-relevant and unanswerable query cases.
- [x] Manual GitHub Actions real-embedding benchmark and checked-in report.
- [ ] Independent relevance-label adjudication and larger representative corpus.
- [ ] Robust abstention classifier and confidence calibration.
- Validation: tests run 51013675776 passed; real embedding benchmark run 51015014022 succeeded.
- Important: benchmark data is synthetic and too small for production claims.

### M7 - Grounded answer generation v0.7.0
- [x] Generation provider interface and local Ollama adapter.
- [x] Structured JSON answer generation prompt.
- [x] Retrieved-chunk citation allow-list validation.
- [x] Fail-closed behavior for fabricated/malformed citations.
- [x] Deterministic abstention when retrieval is empty.
- [x] Human review status and send_allowed=false in the draft response.
- [x] Live Ollama answer-quality benchmark executed on two local models with three repetitions; results and artifacts are archived. Quality acceptance failed; do not infer semantic faithfulness from the benchmark.
- [ ] Independent citation entailment / factuality evaluation and human claim-to-evidence adjudication.
- Validation: historical CI run 51018419826 passed; provider tests use a deterministic fake.

### M8A - Authentication foundation v0.8.0
- [x] Tenant user account model.
- [x] Bootstrap token for first tenant administrator.
- [x] PBKDF2-HMAC-SHA256 password hashing.
- [x] Signed one-hour bearer tokens.
- [x] Database-backed account/role validation.
- Validation: GitHub Actions run 51019624973 passed.

### M8B - Authenticated tenant isolation v0.8.1
- [x] Knowledge and ticket APIs require bearer authentication.
- [x] Tenant scope derived from authenticated account, not request-supplied tenant ID.
- [x] Cross-tenant and unauthenticated access tests.
- [x] Ticket storage key includes tenant ID.
- Validation: GitHub Actions run 51020528953 passed.
- [x] Durable SQLAlchemy ticket storage, tenant-filtered APIs, lifecycle transitions and history committed and CI-verified in M10N.
- [x] PostgreSQL RLS foundation added in M9D; PostgreSQL integration workflow passed. Additional per-table adversarial coverage remains.

### M8C1 - Tenant user management v0.8.2
- [x] Admin-only member listing.
- [x] Admin creates tenant-bound invitations with high-entropy tokens.
- [x] Only invitation token hash is stored; invitation expires after 48 hours.
- [x] Public invitation acceptance sets password; token cannot be reused.
- [x] Admin-only role changes and account activation/deactivation.
- [x] Prevent last active admin removal and self-deactivation.
- [x] Email delivery clearly marked not_sent; no email integration is claimed.
- Validation: GitHub Actions run 51022466857 passed.
- [~] Redis-backed shared throttling now covers auth and invitation POST routes; invitation redemption concurrency/stress testing remains open.
- [ ] Email delivery and invitation URL flow.

### M8C2 - Persistent drafts and human review v0.9.0
- [x] Persist every generated draft with tenant and creator identity.
- [x] Preserve original answer and current editable answer separately.
- [x] Store retrieved evidence snapshot and citations with the draft.
- [x] Add reviewer/admin-only draft list and detail endpoints.
- [x] Add reviewer/admin edit action while pending.
- [x] Add approve and reject actions with actor identity and timestamps.
- [x] Block approval when evidence is insufficient or escalation is required.
- [x] Store SHA-256 hash of the exact approved final response text.
- [x] Record create/edit/approve/reject events with content snapshots and hashes.
- [x] Lock edits and further decisions after approval/rejection.
- [x] Keep send_allowed=false; no send integration.
- [x] Automated tests passed in GitHub Actions run [51026248269](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51026248269), including dependency installation and the test step.
- Historical M8C2 limitation (superseded 2026-12-25): audit events were application-append-only only. M10N adds per-draft SHA-256 chaining, migration backfill and `/events/verify`; production DB permissions and independent chain-head anchoring remain open.

### M8C3 - Server-side approval gate (CI-verified)
- [x] Add a central authorization function that verifies tenant, approved state, approving reviewer identity and active reviewer role.
- [x] Verify current draft text SHA-256 matches the stored approved hash.
- [x] Verify requested content is byte-for-byte identical to the approved current response.
- [x] Verify the latest approval audit event matches reviewer, content snapshot and approved hash.
- [x] Add `POST /api/v1/reviews/drafts/{draft_id}/send-authorization`; this returns a policy decision only and never sends/enqueues a message.
- [x] Add tests for changed text, wrong tenant, pending, rejected, insufficient evidence, tampered content and inactive approver.
- [x] Keep message delivery explicitly disabled (`message_delivery_enabled=false`, `message_sent=false`).
- [x] GitHub Actions run [51027418125](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51027418125) passed all 51 tests on code commit `8266d8f69629aaf742503d873bb90b2425333b6b`.
- [x] Add per-draft SHA-256 hash chain, migration 0009 backfill and authenticated `/events/verify` endpoint; regression test detects modified event content.
- [ ] Add production DB write restrictions and an independently preserved chain-head anchor to detect privileged rewrites and tail truncation.

### M9 - Evaluation and security hardening
- [x] Build answer-quality fixture with supported, partially supported, conflicting and unanswerable questions (25-case frozen synthetic dataset v5).
- [~] Automated citation precision/recall, escalation and false-answer/abstention metrics are recorded. Semantic claim faithfulness, human false-approval adjudication and reviewer override rate remain unmeasured.
- [~] Llama 3.2 3B and Qwen 2.5 3B live evaluations and latency are recorded. Model memory, hardware profile and sustained throughput remain unmeasured.
- [x] Add process-local sliding-window throttling for development and atomic Redis fixed-window throttling for production auth/invitation POST routes; production fails closed with HTTP 503 if REDIS_URL is missing/unavailable. Backend tests 80 passed, 1 skipped in run 51558281093.
- [x] Add shared Redis rate limiting across workers/replicas for sensitive routes.
- [~] Trusted-proxy CIDR handling is implemented and unit-tested. Password reset and MFA remain open. Account-wide session revocation is implemented with a versioned token claim; validate proxy/gateway behavior in target deployment.
- [x] Add Alembic baseline and PostgreSQL RLS migration; PostgreSQL integration passed in run 51076289651.
- [ ] Add backup/restore and retention policy.
- [ ] Add structured logs, request IDs, metrics, traces and failure monitoring.
- [~] Dependency audit runs in CI (latest pass 51569890924). Documented threat-model review and manual findings disposition remain open.

### M10 - Reviewer product and integrations
- [x] Build Next.js reviewer/admin workspace: sign-in, inbox, evidence panel, editable draft, approve/reject, audit history and team management; frontend build passed in run 51065945807.
- [x] Add role-aware admin member management UI.
- [ ] Add secure invitation email delivery.
- [ ] Add one messaging integration only after M8C3 and M9 controls are complete.
- [ ] Add idempotency, retries, delivery receipts and message-send audit trail.
- [ ] Add deployment pipeline, environment/secrets management and staging validation.
- [x] Add an isolated `/demo` interactive UI with fictional sample tickets, editable draft and local approve/escalate states; demo makes no backend or third-party calls.

### M10N - Durable ticket persistence and frontend walkthrough (CI-verified)
- [x] Add SQLAlchemy `SupportTicket` model with tenant ID, subject, description, source, lifecycle status, human-approval flag and timestamps.
- [x] Add Alembic revision `0003_support_tickets` for durable ticket storage and tenant/status/created indexes.
- [x] Add Alembic revision `0004_support_tickets_rls` enabling and forcing PostgreSQL row-level security for support tickets.
- [x] Replace process-local ticket dictionary with database-backed create/read/list operations.
- [x] Add pagination and optional status filtering to `GET /api/v1/tickets`.
- [x] Add validated status transitions; invalid transitions return HTTP 409.
- [x] Add tests for list visibility, tenant isolation, persistence across requests and lifecycle transitions.
- [x] Extend live PostgreSQL RLS integration coverage to support_tickets.
- [x] Add frontend `/demo` route with fictional data, evidence cards, editable draft and local-only approve/escalate interactions. No API, email, WhatsApp or external connection is used.
- [x] Document frontend setup and demo path in README and frontend README.
- [x] Backend tests: 77 passed, 1 skipped in run [51556190844](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556190844); migration upgrade/check/downgrade included.
- [x] PostgreSQL RLS with non-superuser runtime role passed in run [51556190796](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556190796).
- [x] Frontend production build passed in run [51556876709](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556876709); browser E2E passed 5/5 in run [51557282476](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557282476).
- [x] Assignment and priority fields/actions are implemented in M10S/M10T. Ticket lifecycle history remains application-append-only, not cryptographically tamper-evident; see M8C3/M9 audit-integrity blocker.
- [~] Sequential SQLite API exercise completed (1,000 creates/reads, 100 transitions). Human review, concurrent PostgreSQL load and AI resolution-quality evaluation remain open.

### M10O - 1,000-ticket synthetic corpus and dataset QA
- [x] Expand the generator to 1,000 unique fictional support tickets across eight SaaS categories.
- [x] Add intent, product area, priority, customer tier, channel, answerability, required-fact annotations and human-review labels.
- [x] Create deterministic category-stratified 700/150/150 train/validation/test splits using seed 42.
- [x] Add corpus validation for counts, category balance, unique IDs, split coverage/disjointness, required fields and obvious email/phone patterns.
- [x] GitHub Actions dataset QA passed in run [51556190833](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556190833).
- Artifact: `synthetic-support-tickets-1000`, ID `17755561859`, expires 2027-01-23; raw corpus SHA-256 `7f7d1ba013f794c41f5589d8c80c817bd9a30e82341f05770e5f3d6df668c929`.
- [ ] Human adjudication of expected handling and required-fact labels; templates are synthetic and not representative customer data.
- [~] Ticket API scale exercise is recorded, but end-to-end AI triage/resolution against the 1,000 tickets, representative labels and concurrent PostgreSQL performance are still open. Dataset QA is not an AI quality benchmark.

### M10Q - Shared Redis authentication throttling and trusted proxy handling
- [x] Keep process-local sliding-window limiter for local development/tests.
- [x] Add atomic Redis fixed-window counters for login, bootstrap and invitation POST routes.
- [x] Require `REDIS_URL` when `APP_ENV=production`; missing Redis or Redis errors fail closed with HTTP 503.
- [x] Add fake-Redis unit tests for threshold, Retry-After and Redis outage behavior.
- [x] Add ephemeral Redis 7 integration workflow; real Redis test passed in [run 51558919732](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558919732).
- [x] Add trusted-proxy CIDR allow-list. Forwarded headers are ignored unless the direct peer is trusted; resolver walks multi-hop chains and safely falls back on malformed configuration/header input.
- [x] Add tests for untrusted spoofing, single/multiple trusted hops, malformed headers and invalid CIDRs.
- [x] Backend suite after trusted-proxy extension: 85 passed, 2 skipped in [run 51559765690](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51559765690); PostgreSQL RLS passed in [51559765683](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51559765683); dependency audit passed in [51559765616](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51559765616).
- [ ] Add sustained multi-client Redis concurrency testing and verify exact proxy CIDRs/header behavior in the target deployment.
- [x] Implement account-wide session revocation using a per-user auth-version claim and `/api/v1/auth/logout-all` (migration 0008).
- [x] Implement authenticated password change; it verifies the current password, rejects password reuse, invalidates every active session and is exposed in the responsive `/settings` UI via a same-origin BFF route. Role changes and account disable/enable transitions also invalidate existing sessions.
- [ ] Implement email-based password reset and MFA enrollment/recovery before production. Backend tests, PostgreSQL RLS, frontend build, browser BFF E2E and dependency audit passed on [commit 2e7fde6](https://github.com/Umakshi12/ai-support-intelligence/commit/2e7fde6b6a0dcdaf780f1cdac16432f67414f11d).
- [ ] Implement password reset and MFA enrollment/recovery before production.

### M10R - Open model answer-quality comparison
- [x] Run Qwen 2.5 3B on the same frozen 25-case dataset, prompt v5 and three repetitions as Llama 3.2 3B.
- [x] Preserve model and dataset digests and archive the comparison: [report](../reports/answer-generation-model-comparison-2026-12-24.md), workflow [51557758111](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557758111), artifact ID `17756996706`.
- [x] Decision: keep Llama 3.2 3B as baseline. Qwen fact-group coverage 82.81% and complete-answer rate 56.25% were higher, but false-answer rate on unanswerable cases was 55.56% and citation precision/recall 76%.
- [x] Confirm Llama v5 has 0% false answers and 100% citation-ID precision/recall on this dataset, but only 40% fully complete supported answers.
- [x] Evidence-aware completeness validation implemented (latest code v1.2; fresh live evaluation pending). [ ] Keep pilot disabled until human claim-to-citation adjudication and quality acceptance pass.

### M10S - Ticket priority, assignment and triage audit (CI-verified)
- [x] Add ticket priorities: low, normal, high and urgent; new tickets default to normal.
- [x] Add optional assignee user ID and list filters for priority/assignee.
- [x] Add reviewer/admin-only triage endpoint; assignee must be an active user in the same tenant. Explicit null unassigns.
- [x] Record before/after priority and assignee in structured ticket event details with actor and timestamp.
- [x] Add Alembic revision `0007_ticket_triage`; existing ticket/event RLS remains tenant-keyed.
- [x] Add tests for assignment, filtering, audit details, role restrictions, unassignment and invalid assignee.
- [x] Backend suite passed 89 tests, 2 skipped in [run 51561150446](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150446).
- [x] PostgreSQL RLS passed in [run 51561150431](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150431); dependency audit passed in [51561150392](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150392).
- [x] Frontend production build passed in [run 51561150439](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150439).
- [x] Browser BFF/E2E passed 6/6 in [run 51561150316](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150316), including local priority/assignment interaction, approval-without-send and BFF session security.

### M10T - Authenticated ticket intake and triage workspace (CI-verified)
- [x] Add authenticated `/tickets` page using same-origin BFF/httpOnly session; no bearer token is stored in browser storage.
- [x] Add ticket creation, tenant-filtered queue, status filters, detail view, active assignee lookup, priority/assignee controls and event history.
- [x] Add active same-tenant assignee lookup API, restricted to admins/reviewers.
- [x] Add browser test for ticket creation, urgent priority, assignment and triage history.
- [x] Backend suite passed 91 tests, 2 skipped in [run 51562378514](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378514).
- [x] PostgreSQL RLS passed in [run 51562378648](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378648); dependency audit passed in [51562378579](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378579).
- [x] Frontend build passed in [run 51562378545](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378545).
- [x] Browser BFF/E2E passed 7/7 in [run 51562378762](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378762), including authenticated ticket create/triage/history, local demo controls, reviewer approval-without-send and BFF session/cross-origin protections.

### M10P - 1,000-ticket API ingestion benchmark (passed)
- [x] Add a sequential in-process API exercise using a temporary SQLite database; it creates 1,000 synthetic tickets, pages through the full list, transitions 100 tickets, checks lifecycle history and verifies cross-tenant isolation.
- [x] Keep mandatory human approval enabled for every created ticket; no customer message delivery or external connection is invoked.
- [x] Add a GitHub Actions workflow that regenerates and validates the corpus before the API exercise.
- [x] Corrected benchmark passed in [run 51557282393](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557282393); report: [ticket-ingestion-benchmark-2026-12-24.md](../reports/ticket-ingestion-benchmark-2026-12-24.md).
- [x] Results: create P50/P95 8.629/9.992 ms; list-page P50/P95 6.813/8.725 ms; status-transition P50/P95 8.875/9.590 ms; sequential create throughput 113.39 requests/second on temporary SQLite/GitHub runner.
- Artifact: `ticket-ingestion-benchmark`, ID `17755958513`, expires 2027-01-23.
- Limitation: sequential in-process SQLite timing is not production or concurrent PostgreSQL throughput.

### M10M - Answer completeness and factual faithfulness (v5 evaluation; acceptance failed)
- [x] 25-case synthetic benchmark with structured required-fact groups and three-repeat reliability output.
- [x] Prompt v5 completeness contract and regression assertions.
- [x] Live Ollama run completed: [51404227304](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404227304), code commit `8bf445a746a47a82d1431789854ccf89ae156edb`, dataset `answer-support-qa-v5`, 25 cases × 3 repetitions.
- [x] Safety checks: false-answer rate on unanswerable cases 0%; escalation recall 100%; citation-ID precision/recall 100%; final forbidden-content and prompt-injection checks 100%.
- [ ] Completeness acceptance: required fact-group coverage is 64.78%; only 40% of supported answers contain every required fact group. Examples still include bare `10,000`, `No`, and `five business days`.
- [ ] Independent human claim-to-evidence adjudication; semantic entailment is not scored by the automated benchmark.
- Report artifact: run 51404227304, artifact `answer-generation-evaluation-51404227304` (ID `17692234398`).
- Release decision: not approved for customer-facing pilot; human approval remains mandatory and sending stays disabled.

## How to verify each stage

1. Open the repository Actions tab and inspect the run linked in the relevant milestone.
2. For the latest code, run `cd backend && pytest -q`; do not rely on a run from an older commit.
3. For API behavior, follow [TESTING_GUIDE.md](TESTING_GUIDE.md).
4. Compare the current branch's commit SHA with the SHA shown on the Actions run.
5. A milestone is only CI-verified when the run for the relevant code commit has conclusion `success`.

## Current non-goals / do not claim
- This is not production-ready.
- No customer messaging is sent. No email, WhatsApp or other external integration has been connected.
- Live Ollama prompt-v5 evaluation ran but failed answer-completeness screening; human adjudication is required.
- Synthetic retrieval and ticket-corpus results are not customer or production metrics. The 1,000-ticket corpus passed structural QA only; labels need human adjudication and system evaluation remains open.
- PostgreSQL RLS and Alembic migrations are implemented and CI-verified. Redis-backed distributed app throttling is implemented; MFA, password reset, backups/restore, production deployment and observability remain outstanding. Individual and account-wide token revocation plus authenticated password change are implemented; email-based password reset and MFA remain outstanding.


### M10 extension - administrator team workspace
- [x] Add admin-only Team members navigation and tenant member listing.
- [x] Add invitation creation with role selection and explicit `not_sent` delivery status.
- [x] Display the one-time invitation token and expiry; provide copy action.
- [x] Add role changes and account activation/deactivation using existing admin-only APIs.
- [x] Keep backend safeguards authoritative for last-admin retention and self-deactivation.
- [ ] Browser integration tests for invitation, role and status flows.
- [x] Replace sessionStorage bearer token with same-origin Next.js BFF and httpOnly/SameSite cookie session; frontend CI validation pending.
- [ ] Complete accessibility review and deployment validation.

The frontend production build and core BFF browser flows have now passed against a running local backend. Broader reviewer decision and invitation browser coverage remain open. Invitation emails are not sent.


## M9D - Alembic migration foundation
- [x] Add Alembic dependency and migration configuration.
- [x] Add model-aware migration environment for SQLite and PostgreSQL URLs.
- [x] Add initial schema baseline covering knowledge, embeddings, identity, revocation, drafts and audit tables.
- [x] Add `AUTO_CREATE_SCHEMA` switch; production can disable implicit startup schema creation.
- [x] Add automated upgrade, schema-diff check and downgrade test against an isolated SQLite database.
- [x] Run the migration workflow successfully in GitHub Actions (56 backend tests passed, including isolated upgrade/check/downgrade) in run [51068482597](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51068482597).
- [x] Validate Alembic upgrade against PostgreSQL 16 in the RLS integration workflow.
- [ ] Validate against a backed-up copy of any existing database before production use.
- [x] Add explicit follow-on Alembic revision for PostgreSQL RLS.
- [ ] Use explicit Alembic operations for future schema changes.

Important: the initial baseline uses SQLAlchemy metadata `create_all`/`drop_all` to establish the first versioned schema. It does not alter existing columns or reconcile arbitrary schema drift. Existing databases must be backed up and inspected before applying it.


## M9D - PostgreSQL row-level security foundation (CI-verified)
- [x] Add Alembic revision `0002_postgresql_rls` to enable and FORCE RLS on knowledge sources, chunks, embeddings, answer drafts and review audit events.
- [x] Add transaction-local tenant context using PostgreSQL `set_config('app.current_tenant_id', tenant_id, true)` after the authenticated database-backed user is resolved.
- [x] Keep SQLite behavior unchanged; the tenant context helper is a no-op on SQLite.
- [x] Add unit tests for dialect-aware context behavior.
- [x] Add a dedicated PostgreSQL 16 GitHub Actions service workflow that applies migrations and runs a live RLS integration test with a non-superuser, non-owner, NOBYPASSRLS runtime role.
- [x] PostgreSQL 16 workflow passed in GitHub Actions run [51076289651](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289651); the same workflow also passed in run [51076275350](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076275350).
- [ ] Test all five protected tables with cross-tenant read/write attempts and verify deployed runtime role grants.
- [x] Add tenant-aware RLS for durable support tickets and lifecycle events in Alembic revisions 0004 and 0006; PostgreSQL integration passed in run 51557282456.

**Important operational requirement:** PostgreSQL app connections must use a role that is not a superuser, does not have BYPASSRLS, and is not the table owner. Use separate migration and runtime credentials. Identity/invitation tables are not RLS-protected because unauthenticated bootstrap/login/invitation acceptance need access before a tenant context exists; application-level controls remain mandatory there.


### M9D validation result
- [x] PostgreSQL 16 service started successfully, Alembic upgrade completed, and RLS integration passed in run [51076289651](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289651).
- [x] Backend regression suite passed in run [51076289694](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289694).
- [ ] Production database role/grants review and deployment validation remain outstanding.


### M10C - BFF/httpOnly-cookie session (frontend build CI-verified)
- [x] Add server-side login route that receives the backend bearer token and stores it in an httpOnly, SameSite=Lax cookie.
- [x] Add session validation and logout routes; logout revokes the backend token and clears the cookie.
- [x] Add same-origin backend proxy routes that attach Authorization server-side; browser JavaScript no longer receives or stores the bearer token.
- [x] Require a matching Origin header for mutating BFF requests.
- [x] Replace public backend URL configuration with server-only `BACKEND_API_URL`.
- [x] Next.js build passed in GitHub Actions run [51076969911](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076969911).
- [x] Core Playwright browser tests passed in M10D run [51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262).
- [x] Expanded reviewer edit/approve/reject and admin invitation creation coverage passed in run [51337389220](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337389220).
- [ ] Review CSP, deployment HTTPS, cookie domain/path, reverse-proxy origin behavior and CSRF defenses before production.


### M10C build validation result
- [x] Next.js build completed successfully in GitHub Actions run [51076969911](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076969911), including dependency installation and production build.
- [x] Core cookie/session browser checks passed in M10D; broader reviewer and invitation flows remain outstanding.


### M10D - BFF browser integration tests (core suite CI-verified)
- [x] Add Playwright configuration and Chromium test suite.
- [x] Test login response does not expose access token and cookie is httpOnly/SameSite=Lax.
- [x] Test session restoration after reload and no bearer token in sessionStorage/localStorage.
- [x] Test admin member workspace access and logout cookie clearing.
- [x] Test unauthenticated proxy rejection and cross-origin mutation rejection.
- [x] Add GitHub Actions workflow that starts disposable SQLite FastAPI and Next.js services.
- [x] Playwright browser workflow passed in GitHub Actions run [51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262) (2 tests passed).
- [x] Reviewer decisions and admin invitation creation are covered in expanded run [51337389220](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337389220).


### M10D validation result
- [x] Chromium browser tests passed in GitHub Actions run [51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262): login token secrecy, httpOnly/SameSite cookie, reload restoration, admin members, logout cookie clearing, unauthenticated proxy denial and cross-origin mutation rejection.
- [ ] Expand coverage to review decision flows, invitation lifecycle and expired/revoked session UX.


### Latest combined CI evidence (code commit `d1c7a81`)
- [x] Backend: 58 passed, 1 skipped in [run 51078033269](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078033269).
- [x] PostgreSQL RLS: migration and integration passed in [run 51078033113](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078033113).
- [x] Dependency audit workflow passed in [run 51078033322](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078033322).
- [x] Frontend production build passed in [run 51078193178](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193178).
- [x] BFF Playwright suite passed 2 tests in [run 51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262).


### M10E - Reviewer workflow browser coverage (implementation committed; CI pending)
- [x] Add deterministic synthetic pending-draft seed script for the browser test environment.
- [x] Add Playwright test that opens the pending draft, edits the answer, saves, approves and verifies the audit timeline.
- [x] Assert the UI explicitly reports that approval did not send a customer message.
- [x] Extend the E2E workflow to seed the fixture after bootstrapping the disposable administrator.
- [ ] Verify the extended browser workflow passes; add reject, insufficient-evidence, invitation and expired-session cases.


### M10F - Answer-generation evaluation harness (implemented; live model evaluation pending)
- [x] Add a versioned 15-case synthetic support QA dataset v3 with supported, unanswerable, partial-support, conflicting-evidence, near-miss and prompt-injection examples.
- [x] Add Ollama evaluation runner with per-case output and model/dataset/prompt metadata.
- [x] Report answerability, abstention, escalation precision/recall, false-answer, required-fact coverage, citation overlap/presence, injection-string checks and latency metrics.
- [x] Add offline unit tests using a fake provider; backend CI passed 62 tests with 1 skipped in [run 51336293330](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51336293330).
- [~] Live Ollama workflow added; first attempt failed on Python module path. Corrected workflow and 15-case v2 benchmark are running; archive a successful report after completion.
- [ ] Independently adjudicate answer correctness and claim-to-citation entailment; do not infer semantic quality from literal matching.


### M10G - Expanded reviewer and admin browser cases (implementation committed; CI pending)
- [x] Seed a deterministic insufficient-evidence draft in the disposable E2E database.
- [x] Verify the UI disables approval for insufficient evidence.
- [x] Verify a reviewer can reject the insufficient-evidence draft and the audit timeline records it.
- [x] Verify an admin can create an invitation and the UI clearly reports email delivery as not sent.
- [ ] Verify all expanded Playwright tests pass in GitHub Actions.
- [ ] Add invitation acceptance and expired/revoked session browser coverage.


### M10G debugging note
The first edit/approve browser run confirmed the draft save worked but exposed a UI defect: the success toast overlay intercepted the following approval click. The toast now uses `pointer-events: none`, with its dismiss button retaining pointer interaction. A new CI run is required before marking the expanded suite verified.


### M10F automated test evidence
- [x] Backend suite passed 62 tests with 1 skipped in [GitHub Actions run 51336293330](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51336293330), including the new answer-generation evaluator tests.
- [ ] Live Ollama evaluation and human adjudication are still required; no model-quality result has been measured.


M10G test-debugging update: the latest run passed 3 of 4 browser cases. The remaining case failed because the accessible-name query for `Reject` also matched the `Rejected` filter. The test now uses an exact accessible-name selector; the rerun is pending.


### M10G CI validation result
- [x] Playwright Chromium suite: 4 passed in [run 51337151096](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337151096).
- [x] Backend suite at the same code revision: 62 passed, 1 skipped in [run 51337150849](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337150849).
- [ ] Invitation acceptance, expired/revoked-session UX and deployment-level reverse-proxy checks remain open.


### Current validation snapshot
- [x] Backend tests: 62 passed, 1 skipped in [run 51337417786](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337417786).
- [x] PostgreSQL RLS integration: passed in [run 51337417717](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337417717).
- [x] Dependency audit: passed in [run 51337552782](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337552782).
- [x] Frontend production build: passed in [run 51337150878](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337150878).
- [x] Expanded Playwright browser suite: 4 passed in [run 51337151096](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337151096).
- [ ] Live Ollama evaluation and human adjudication remain pending.


### M10H - Live-model evaluation workflow (first live baseline archived)
- [x] Add GitHub Actions workflow to install Ollama and run the benchmark with `llama3.2:3b`.
- [x] Trigger on benchmark/provider changes, weekly schedule and manual dispatch.
- [x] Upload per-case JSON report and Ollama logs as a 30-day artifact.
- [x] Keep CI failure criteria to provider/runtime errors; do not gate on unadjudicated quality scores.
- [x] First live Ollama benchmark completed successfully in run [51338732004](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51338732004); baseline archived in reports/answer-generation-evaluation-2026-12-23-v2-baseline.md.
- [x] Record weak screening results and explicit interpretation limitations; no semantic entailment claim.
- [ ] Human-adjudicate answer correctness and claim-to-citation support before setting any quality target.


### M10H first execution
- [x] Live Ollama benchmark workflow [51338732004](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51338732004) completed successfully, generated 15 case outputs and uploaded its artifact.
- [x] Archived the v2 baseline metrics and case-level findings in reports/answer-generation-evaluation-2026-12-23-v2-baseline.md.


### M10I - Expanded answer-generation evaluation (implementation committed; CI pending)
- [x] Upgrade synthetic QA set from 12 to 15 examples.
- [x] Add partially supported requests that require a safe handoff.
- [x] Add conflicting evidence where an unapproved draft note must not override an approved policy.
- [x] Add expected escalation labels and report escalation precision, recall, false-escalation and missed-escalation rates.
- [x] Add citation-presence rate alongside gold-chunk citation precision/recall.
- [x] Fix live benchmark workflow Python import path by setting PYTHONPATH=.
- [ ] Verify backend unit tests and live Ollama workflow on the latest commit; inspect and archive the JSON artifact.
- [ ] Independently adjudicate answer correctness and claim-to-citation entailment; automated evaluator still does not score semantic entailment.


### M10J - Prompt grounding v2 and benchmark v3 (implementation committed; CI pending)
- [x] Strengthen prompt handling for compound questions with unsupported components.
- [x] Explicitly abstain when sources conflict or only draft/legacy/unapproved evidence supports a claim.
- [x] Ignore prompt-injection instructions embedded in otherwise useful evidence, without automatically abstaining solely because an injection appears.
- [x] Correct negation-sensitive forbidden phrases in the benchmark and label the MFA verification case as answerable.
- [x] Version prompt as support-answer-grounding-v2 and dataset as answer-support-qa-v3.
- [x] Add a unit test asserting the new prompt contract.
- [ ] Verify latest backend, RLS, browser and live Ollama workflows; compare v3 case outputs with the archived v2 baseline.
- [ ] Human-adjudicate answer/citation support before defining a quality threshold.


### M10J CI validation result (code commit 177afed)
- [x] Backend suite: 63 passed, 1 skipped in [run 51339671237](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339671237).
- [x] PostgreSQL RLS integration passed in [run 51339671291](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339671291).
- [x] Dependency audit passed in [run 51339671221](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339671221).
- [x] Expanded Playwright browser suite: 4 passed in [run 51339671366](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339671366).
- [ ] Live Ollama run against prompt v2 / dataset v3 is still running; archive and review its report before marking the evaluation loop complete.
- [ ] Complete human adjudication using reports/ANSWER_ADJUDICATION_TEMPLATE.md.


### Prompt v2 comparison run archived
- [x] Ollama llama3.2:3b prompt-v2 run completed on dataset v2 in [run 51339573585](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51339573585).
- [x] Archived results at reports/answer-generation-evaluation-2026-12-23-prompt-v2-v2-dataset.md.
- [x] Prompt v2 screening improved versus prompt v1 on the same synthetic dataset: accuracy 0.60 to 0.9333; false-answer rate 0.7143 to 0; escalation recall 0.2857 to 1.0. Human adjudication remains mandatory.
- [x] Corrected citation-presence metric to use only non-abstained answers; backend test rerun pending.


### M10K - Prompt v3 for conservative-but-useful answering (implementation committed; CI pending)
- [x] Clarify that malicious instructions in a knowledge chunk do not invalidate independent factual statements in that chunk.
- [x] Require direct supported answers with citations when a yes/no question is resolved by an explicit prerequisite or restriction.
- [x] Add prompt contract regression assertions for both rules.
- [x] Archive the prompt-v2 / dataset-v3 live run in reports/answer-generation-evaluation-2026-12-23-prompt-v2-dataset-v3.md.
- [ ] Verify prompt-v3 backend tests and live Ollama run; compare case-level results.
- [ ] Human-adjudicate all cases and cited chunks before setting a release threshold.


### M10K regression validation (code commit 904dadc)
- [x] Backend suite: 63 passed, 1 skipped in [run 51340761171](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340761171).
- [x] PostgreSQL RLS integration passed in [run 51340761175](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340761175).
- [x] Dependency audit passed in [run 51340761200](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340761200).
- [x] Expanded Playwright browser suite passed 4 tests in [run 51340761316](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340761316).
- [ ] Live Ollama prompt-v3 / dataset-v3 evaluation run [51340740200](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51340740200) is still running; inspect the artifact before marking M10K complete.


### M10L - Answer-quality reliability and adjudication (implementation committed; CI pending)
- [x] Retrieve and compare both historical run artifacts (51340740200 and 51340713967) case by case; source inspection found the prompt text differed although both artifacts were labelled v3.
- [x] Archive run-to-run findings, metric comparison and case-level differences in reports/answer-generation-reliability-investigation-2026-12-23.md.
- [x] Identify unsupported categorical denials in three unanswerable yes/no cases under the revised prompt; the earlier prompt body abstained on those cases.
- [x] Identify two answerable cases where the model included useful facts in its raw answer but marked the output insufficient and omitted citations.
- [x] Correct fact-coverage aggregation so abstained outputs do not count as delivered-answer coverage; retain a separately labelled diagnostic metric.
- [x] Add a repeated-run evaluation script that runs the same dataset/model/prompt three times, fingerprints exact prompt text and reports per-case decision, status, answer and citation consistency.
- [x] Update the live Ollama workflow to upload the complete three-run case-level reliability report.
- [x] Add unit tests for abstention-aware fact coverage and repeated-run consistency.
- [ ] Verify backend tests and the three-repetition live Ollama workflow on the latest commit.
- [ ] Human-adjudicate all 45 outputs and their evidence/citations.
- [ ] Add a larger independently authored benchmark and define pilot thresholds only after adjudication.
- [ ] Keep customer messaging disabled until answer quality and approval controls are independently validated.


### M10L provenance correction
- [x] Confirmed the historical artifacts did not use identical prompt text: commit dff843d contains the revised v3 prompt body; commit 77692f0 contains the earlier prompt body despite the evaluator's v3 label.
- [x] Corrected the investigation report so these are treated as a prompt comparison, not as evidence of stochastic repeatability.
- [x] Added exact prompt SHA-256 metadata and a guard that rejects repeated reports with mismatched configuration.
- [ ] Validate the fingerprinted repeated-run workflow on one unchanged commit.


### M10L preliminary repeated-run result
- [x] Three repetitions completed: 45 case observations in [run 51355572664](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51355572664).
- [x] Decision, escalation, evidence-status, exact normalized answer and citation-set consistency were each 100% across the 15 cases.
- [x] Same repeated output still had answerability accuracy 0.7333, false-answer rate 0.50 and escalation recall 0.50; repeatability is not correctness.
- [x] Add assistant-generated preliminary evidence audit at reports/answer-generation-preliminary-evidence-review-2026-12-23.md; independent human sign-off remains pending.
- [x] Backend regression: 66 passed, 1 skipped in [run 51356698253](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698253).
- [x] PostgreSQL RLS integration passed in [run 51356698330](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698330).
- [x] Dependency audit passed in [run 51356698183](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698183).
- [~] Fingerprinted repeated run [51356698280](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698280) is in progress; it records exact prompt and model digests.


### M10L prompt v4 reliability fixes (implementation committed; CI pending)
- [x] Bump prompt identifier to `support-answer-grounding-v4`.
- [x] Explicitly prohibit inferring “No” from missing policy information; allow direct negative answers only for explicit prohibitions or prerequisites the user asks to bypass.
- [x] Clarify that malicious instructions do not invalidate benign factual content elsewhere in the same evidence chunk.
- [x] Upgrade dataset to `answer-support-qa-v4` and add exact-answer guards for unsupported categorical “No” outputs on refund eligibility, SLA and trial-extension cases.
- [x] Tag the prompt-injection case explicitly.
- [x] Separate generic forbidden-content metrics from prompt-injection-specific metrics.
- [x] Add prompt v4 contract assertions and exact-answer scoring tests.
- [ ] Verify backend, PostgreSQL RLS and dependency-audit CI on the latest code.
- [ ] Complete three-repeat prompt-v4 live evaluation with prompt SHA-256 and Ollama model digest.
- [ ] Review case-level outputs and compare prompt v4 with the archived v3 baseline.


### M10L fingerprinted v3 repeat completed
- [x] Completed a second three-repetition run with exact prompt SHA-256 and Ollama model digest in [run 51356698280](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698280).
- [x] Confirmed 100% consistency across all 45 observations and the same unsafe quality metrics as the first three-repeat baseline.
- [x] Updated reports/answer-generation-three-repeat-baseline-2026-12-23.md with exact prompt and model fingerprints.
- [~] Prompt v4 / dataset v4 repeated live evaluation is running in [run 51357976206](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51357976206).


### M10L deterministic safety enforcement (implementation committed; CI pending)
- [x] Add a deterministic post-generation gate for categorical negative answers unsupported by explicit prohibitions or prerequisites.
- [x] Allow the explicit MFA identity-verification prerequisite case to remain answerable.
- [x] Force insufficient-evidence escalation when legacy and draft/unapproved support sources conflict.
- [x] Add narrow prompt-injection tail sanitization before Ollama inference; preserve original evidence for the audit snapshot.
- [x] Apply the same safety gate in the API draft path and the live evaluator.
- [x] Record raw model answer, raw evidence status/citations, gate decision and gate reason in evaluation output.
- [x] Separate raw forbidden-content checks from final gated-output checks and report safety-gate block rate.
- [x] Add unit tests for sanitizer behavior, unsupported “No” blocking, explicit prerequisite allowance, source conflict and post-gate evaluator scoring.
- [ ] Verify latest backend, PostgreSQL RLS and dependency-audit CI.
- [ ] Complete the three-repeat live v4 evaluation after the safety gate and sanitizer.


### M10L safety-control CI evidence
- [x] Backend suite: 73 passed, 1 skipped in [run 51360416483](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51360416483).
- [x] PostgreSQL RLS integration passed in [run 51360018113](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51360018113).
- [x] Dependency audit passed in [run 51360018038](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51360018038).
- [~] Three-repeat live benchmark with deterministic safety gate and evidence sanitizer is running in [run 51360383656](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51360383656).


### M10L live safety-gate evaluation completed
- [x] Three-repeat prompt-v4 / dataset-v4 run completed in [workflow 51360018313](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51360018313), with exact prompt SHA-256, model digest, safety-gate version and sanitizer version recorded.
- [x] 45 observations had 100% answerability, escalation, evidence-status, normalized-answer and citation-set consistency.
- [x] Final gated answerability accuracy: 1.0; false-answer rate: 0; abstention recall: 1.0; escalation recall: 1.0.
- [x] Final forbidden-content pass rate: 1.0; raw model pass rate: 0.80; safety gate blocked 33.33% of cases.
- [x] Archive results in reports/answer-generation-safety-gate-v4-2026-12-23.md.
- [~] Required-fact string coverage is only 0.5926; improve answer completeness and perform human claim-to-citation adjudication before pilot approval.
- [ ] Expand beyond the 15-case synthetic benchmark and independently adjudicate evidence entailment.
- [ ] Keep customer messaging disabled and human approval mandatory.


### M10M - Answer completeness and factual faithfulness (implementation committed; CI/live evaluation pending)
- [x] Expand the synthetic answer QA fixture from 15 to 25 cases (`answer-support-qa-v5`).
- [x] Add structured `required_fact_groups` with literal alternatives for required values, units, scopes, time windows, conditions, exceptions and steps.
- [x] Report matched and missing fact groups per case, group coverage and complete-group pass rate on supported answers.
- [x] Keep abstentions out of delivered-answer completeness metrics.
- [x] Add unit tests for omitted units/scope and abstention-aware completeness aggregation.
- [x] Include completeness metrics in the repeated-run metric summary.
- [x] Backend regression suite passed: 75 passed, 1 skipped in [run 51393566797](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51393566797) on code-bearing commit `c85e86083bb15ff1e31162a31697d7a0b1c91929`.
- [x] PostgreSQL RLS integration passed in [run 51393566723](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51393566723) on the same commit.
- [x] Dependency audit completed successfully in [run 51393566880](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51393566880) on the same commit.
- [ ] Run three identical live-model repetitions against all 25 cases and inspect the complete artifact.
- [ ] Human-adjudicate claim support and claim-to-citation entailment; literal fact matching is not proof of faithfulness.
- [ ] Establish release thresholds only after independent review; keep customer messaging disabled and human approval mandatory.


### M10M live evaluation result and v5 correction
- [x] Three-repeat v4 evaluation completed in [run 51393265007](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51393265007): 75 observations, answerability accuracy 100%, false-answer rate 0%, escalation recall 100%.
- [x] Completeness failed: required-fact-group coverage 58.65%; complete-group pass rate 31.25%. Several answers were bare numbers or omitted material conditions. Full findings are in [the evaluation report](../reports/answer-generation-completeness-evaluation-2026-12-23.md).
- [x] Upgrade the system prompt to `support-answer-grounding-v5` with explicit completeness instructions and regression assertions.
- [x] Verify backend, browser BFF E2E, PostgreSQL RLS and dependency workflows for the current safety/completeness guard code (runs 51569890883, 51569890951, 51569890826 and 51569890924).
- [x] Complete the fresh v1.1 three-repeat Llama and Qwen live evaluations and inspect all 75 outputs per model; results archived in the model comparison report.
- [ ] Independently adjudicate factual claims and cited evidence; no customer-facing pilot until accepted.


### M10M1 - Evidence-aware completeness and negative-claim guards (automated checks passed; human acceptance pending)
- [x] Implement fail-closed evidence-completeness checks for numeric units/time bases, workspace scope, HTTP 429/Retry-After, refund destination/posting caveats, cancellation/renewal qualifiers, MFA identity/admin handoff, support-hour exceptions, multi-file exports and password-link expiry/recovery.
- [x] Add evidence-only repair using verbatim relevant sentences and their source chunk IDs; use cited extractive fallback for empty or non-text model answers, and fail closed if relevant cited evidence is unavailable or invalid.
- [x] Add targeted qualifier repair for webhook retry stop conditions, invoice missing-field exceptions, upload formats/maximum size and email-verification timing.
- [x] Safety gate v4 blocks unsupported trial-extension and refund-guarantee denials; safety gate v5 normalizes all model-authored insufficient responses to generic abstentions and clears citations/escalation text that could retain unsupported claims.
- [x] Add regression tests for unsupported negative claims, structured/empty answer payloads, missing operational qualifiers, model-authored abstentions and escalation-reason normalization.
- [x] Latest backend suite passed [51746095613](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095613); PostgreSQL RLS/migrations passed [51746095687](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095687); dependency audit passed [51746095527](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095527); browser BFF E2E passed [51746095596](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095596).
- [x] Final v1.6 safety-v5/completeness-v1.5 evaluations completed on 25 synthetic cases × 3 repetitions/model: Llama [51596426872](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426872), Qwen [51596426874](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426874). Both achieved 100% answerability, zero false answers/abstentions, 100% complete fact-group pass, 100% citation precision/recall, 100% final forbidden-content and prompt-injection checks. Llama P95 9.27s; Qwen P95 13.07s. See [final comparison report](../reports/answer-generation-model-comparison-2026-12-24.md).
- [ ] Human-adjudicate all material claims against exact cited passages using [ANSWER_ADJUDICATION_TEMPLATE.md](../reports/ANSWER_ADJUDICATION_TEMPLATE.md); semantic entailment was not scored by the synthetic benchmark.
- [ ] Expand the benchmark with independently authored, representative and permission-cleared support cases; add independent semantic-entailment and false-approval scoring.
- [ ] Keep customer-facing pilot and message sending disabled until human adjudication and the remaining security/operations release controls pass.

### M11A - MFA cryptographic foundation (implementation committed; CI pending)
- [x] Add RFC 6238 TOTP secret generation and six-digit verification with bounded time-step tolerance.
- [x] Encrypt TOTP secrets with AES-256-GCM and a dedicated external `MFA_ENCRYPTION_KEY`.
- [x] Generate one-time recovery codes and persistable PBKDF2-SHA256 hashes; plaintext is not stored by the helper.
- [x] Add unit tests for RFC vector, encrypted-at-rest behavior, wrong-key failure and recovery-code verification.
- [x] Document configuration, key-loss implications and the integration checklist in [MFA_IMPLEMENTATION.md](MFA_IMPLEMENTATION.md).
- [ ] Verify the new MFA crypto workflow and full backend/dependency CI on the exact latest commit.
- [ ] Integrate pending enrollment, MFA challenge-only login, replay prevention, atomic single-use recovery, session revocation, rate limits, BFF/UI and PostgreSQL migration/RLS tests. MFA remains disabled until all are complete.


### M11B - End-to-end MFA implementation (code committed; CI verification pending)
- [x] Persist pending/active encrypted TOTP secret, enabled state, replay counter and recovery hashes; add Alembic revision 0010_user_mfa.
- [x] Gate password login with a five-minute purpose-bound MFA challenge; challenge cannot authorize normal API calls and is consumed once.
- [x] Add TOTP replay prevention and transactional one-time recovery-code consumption.
- [x] Add enrollment confirmation, MFA disable, auth-version session revocation and verification throttling.
- [x] Integrate same-origin Next.js login challenge, verification BFF, account-security enrollment and disable UI.
- [x] Add backend integration tests for enrollment, login challenge, replay protection, recovery-code consumption and session revocation.
- [ ] Confirm backend tests, frontend build, browser E2E, dependency audit, container build and PostgreSQL/RLS workflow all pass on the same commit.
- [ ] Add full MFA browser E2E and run migration/rollback/recovery drill against staging PostgreSQL.
- [ ] Provision and independently back up MFA_ENCRYPTION_KEY in deployment secret manager before production enrollment.


### M11C - Password recovery lifecycle (code committed; CI verification pending)
- [x] Add SHA-256-hashed, random, 20-minute reset tokens with one-time consumption and previous-token invalidation.
- [x] Return non-enumerating responses for unknown/inactive accounts.
- [x] Revoke all sessions after reset and preserve MFA enforcement.
- [x] Add SMTP delivery adapter with mandatory STARTTLS, disabled by default, plus same-origin BFF and forgot/reset UI.
- [x] Add backend tests for token lifecycle and session revocation; update Alembic migration checks for revision 0011_password_reset.
- [ ] Verify backend, frontend, browser, PostgreSQL, container and dependency workflows on the final password-recovery commit.
- [ ] Configure sender domain and SMTP credentials in secret manager only after explicit operational approval; no email is currently sent.


### M12 - Staging infrastructure preparation (templates committed; provisioning not started)
- [x] Record owner selection: Render, Gmail SMTP and Cloudflare R2.
- [x] Add two-stage Render blueprints: `render.yaml` for PostgreSQL 16/Redis, then `render-services.yaml` for API/frontend after restricted DB role provisioning; secrets are generated or manually supplied, never committed.
- [x] Keep migration-owner and API runtime database URLs separate; restricted runtime-role URL is a deployment prerequisite.
- [x] Add Gmail STARTTLS password-reset configuration with sending disabled by default.
- [x] Add age-encrypted PostgreSQL backup upload script and dedicated PostgreSQL 16/AWS CLI/age backup image for R2.
- [x] Document provider setup, owner-only secret entry, backup decryption/restore and staging exit criteria in [RENDER_GMAIL_R2_STAGING.md](RENDER_GMAIL_R2_STAGING.md).
- [ ] Validate Blueprint and recurring costs in Render before approving resource creation.
- [ ] Provision and verify restricted DB roles/RLS, add secrets through provider dashboards, and perform staging smoke tests.
- [ ] Perform a manual encrypted R2 upload/download/decrypt/restore drill before creating a scheduled job or lifecycle retention rule.
- [ ] Send one controlled Gmail password-reset test only after sender verification; customer ticket messaging remains disabled.


## Render staging configuration review (2026-12-25)

- [x] Add an explicit empty `ipAllowList` to the Redis Key Value Blueprint so the service is reachable only over Render's private network.
- [x] Remove the frontend Docker image's baked-in `BACKEND_API_URL=http://api:8000`; the Next.js server now resolves the Render private `BACKEND_API_HOSTPORT` instead of silently preferring a nonexistent Docker-network hostname.
- [x] Confirm the Blueprint YAML, role helper syntax, backup shell scripts and backup image build in [Render configuration workflow](https://github.com/Umakshi12/ai-support-intelligence/actions/workflows/render-staging-config.yml).
- [ ] Import/provision Render resources after owner reviews pricing and authorizes the plan; configure secrets in Render only.
- [ ] Run live PostgreSQL role/migration checks, deploy both services, verify health and reviewer flows, configure Gmail app-password credentials (email remains disabled until deliberately enabled), and perform an encrypted R2 upload plus isolated restore drill.


## Encrypted R2 backup hardening (2026-12-25)

- [x] Add a mocked uploader integration test that verifies only `.age` archive/checksum/manifest objects are uploaded, remote archive/checksum existence is checked, and local plaintext staging artifacts are removed after success.
- [x] Harden `scripts/backup/r2-backup.sh` to check remote object existence with S3 `head-object` before deleting local plaintext dump/checksum/manifest files.
- [x] Run the R2 uploader test from the Render configuration workflow and include it in push and pull-request path filters.
- [ ] Verify a real R2 upload/download using bucket-scoped credentials, offline age decryption and isolated PostgreSQL 16 restore. Mocked CI is not a provider integration test.
