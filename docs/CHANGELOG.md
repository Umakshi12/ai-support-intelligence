# Changelog

## Milestone 7 - Grounded answer drafting (automated tests passed)
- Added a provider protocol and local Ollama chat provider, configurable through `OLLAMA_BASE_URL`, `OLLAMA_MODEL` and `OLLAMA_TIMEOUT_SECONDS`.
- Added `POST /api/v1/knowledge/draft` to retrieve evidence and return a structured support-response draft.
- Added response schemas for answer text, evidence status, source/chunk citations, character offsets, escalation metadata, review status and send permission.
- Added backend citation allow-listing; malformed or non-retrieved citation IDs fail closed to an insufficient-evidence escalation.
- Added deterministic abstention without an LLM call when retrieval returns no active chunks.
- Added prompt instructions to treat retrieved text as untrusted evidence rather than executable instructions.
- Added tests for supported drafts, fabricated citation rejection and empty-retrieval abstention; GitHub Actions run [51018419826](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51018419826) passed.
- No customer messaging or send integration was added; every response remains pending human review and `send_allowed=false`.
- Limitation: citation membership is not proof of semantic entailment, and model-reported sufficiency is not calibrated. Live Ollama behavior has not yet been benchmarked.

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
- No OCR, reviewer workflow or deployment.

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
- No OCR, learned reranking, reviewer workflow or deployment.


## Milestone 8A - Authentication foundation (v0.8.0; automated tests passed in [run 51019624973](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51019624973))
- Added a SQLAlchemy user identity model with tenant association, unique email, role and active status.
- Added salted PBKDF2-HMAC-SHA256 password hashing and constant-time verification.
- Added signed HS256 bearer tokens with one-hour expiry and database-backed account validation.
- Added secret-protected initial tenant bootstrap, login and current-account endpoints.
- Added admin, reviewer and agent role values plus a reviewer authorization dependency for the upcoming review API.
- Added automated tests for password hashing, bootstrap secret rejection, login and authenticated identity lookup.
- Added email-validator for validated account email fields.
- Security limitation: existing ticket and knowledge routes still accept caller-supplied tenant IDs and have not yet been migrated to authenticated tenant context. This release is not safe for public exposure or customer data; no review or send action exists.


## Milestone 8B - Authenticated tenant isolation (v0.8.1; tests passed in [run 51020442553](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51020442553))
- Protected knowledge source upload/list/read/delete, indexing, search and answer-draft endpoints with database-backed bearer authentication.
- Removed caller-controlled tenant_id from knowledge data route signatures; service scope now comes from the authenticated principal.
- Kept stateless document preview public because it does not persist or access tenant-owned data.
- Protected ticket validation, creation and retrieval endpoints with authentication.
- Changed the local ticket store key to (tenant_id, ticket_id) to prevent cross-tenant ticket retrieval.
- Updated integration tests to provision and authenticate users, and cover unauthenticated rejection, tenant spoofing and cross-tenant source/ticket denial.
- Remaining: invitations and role management, persistent review records, immutable audit events, approve/edit/reject, send gate, database migrations, PostgreSQL RLS and additional production hardening.


## 0.8.2 - Tenant user management (Milestone 8C1)
- Added tenant invitation persistence with hashed one-time tokens and a 48-hour expiry.
- Added admin-only member listing and invitation creation.
- Added invitation acceptance with password setup.
- Added admin-only member role changes and activation/deactivation.
- Protected the last active tenant administrator and blocked self-deactivation.
- Added tests for invite acceptance/reuse, RBAC, role changes and admin safeguards.
- No email delivery is configured; invitation responses explicitly return `delivery_status: not_sent`.

Known limitations:
- No persistent draft/review workflow or audit events yet.
- Invitation redemption concurrency and rate limiting are not load-tested.
- No Alembic migrations, PostgreSQL RLS, MFA, password reset, token revocation or production security audit.
- Customer-facing message sending remains unavailable.


## 0.9.0 - Persistent drafts and human review (Milestone 8C2)
- Persist generated drafts, original/current answer text, citations and retrieved evidence snapshots.
- Added tenant-scoped reviewer/admin list and detail endpoints.
- Added edit, approve and reject transitions for pending drafts.
- Approval is blocked for insufficient evidence and escalation-required drafts.
- Store the SHA-256 hash of the exact approved final response.
- Record create/edit/approve/reject events with actor IDs, timestamps, content snapshots and hashes.
- Lock approved/rejected drafts against later changes.
- Added automated workflow tests; GitHub Actions run [51026248269](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51026248269) passed.
- Sending remains disabled, including after approval.

Known limitations: audit rows are not tamper-proof against privileged database access; no send gate, messaging adapter, migrations, PostgreSQL RLS or reviewer frontend.


## Unreleased - Milestone 8C3 server-side approval gate
- Added a centralized send-authorization service that verifies tenant ownership, approved state, supported evidence, escalation state, active approving reviewer, exact current-content SHA-256 and the latest matching approval audit event.
- Added `POST /api/v1/reviews/drafts/{draft_id}/send-authorization` for a policy decision on exact approved content.
- The endpoint explicitly returns `message_delivery_enabled: false` and `message_sent: false`; no messaging adapter is connected and no customer message is sent.
- Added integration tests for exact-content authorization and denial of changed text, wrong tenant, pending, rejected, insufficient-evidence, tampered content and inactive approver cases.
- GitHub Actions run [51027418125](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51027418125) passed all 51 tests on code commit `8266d8f69629aaf742503d873bb90b2425333b6b`.
- Remaining: tamper-evident audit chain/DB controls, migrations, PostgreSQL RLS, reviewer frontend and messaging integration.


## Unreleased - M9A security baseline
- Added `docs/THREAT_MODEL.md` with assets, trust boundaries, threat register, security invariants, validation plan and release-blocking gaps.
- Added `.github/workflows/security-audit.yml` to run pip-audit on pushes, pull requests and a weekly schedule, retaining a JSON report artifact.
- The first audit result is pending; the workflow uses a warning/reporting posture so findings must be reviewed and fixed or explicitly dispositioned before release.
- No application runtime behavior or version number changed. This is not a completed security audit.


## Unreleased - M9B sensitive endpoint throttling
- Added process-local sliding-window throttling for login (10/minute), bootstrap (5/minute), invitation acceptance (10/minute) and invitation creation (10/minute).
- Exceeded requests receive HTTP 429 and a Retry-After header.
- Added automated tests for login throttling and non-sensitive endpoint behavior.
- This is not a distributed limiter: state is per process and resets on restart. Configure a trusted gateway/WAF for multi-worker production deployments.
- CI exposed shared in-process state across TestClient tests; an explicit test reset hook is now committed. The final combined CI result is pending.


## Unreleased - M9C individual session revocation
- Added a unique jti to each newly issued access token and require it during token validation.
- Added a database-backed revoked_access_tokens record and check on authenticated requests.
- Added POST /api/v1/auth/logout to revoke only the presented token; other active sessions for the same user remain valid.
- Added an integration test for logout, rejected reuse of the revoked token and continued validity of a second session.
- Added documentation for testing and migration limitations. GitHub Actions run 51065153123 passed all 54 backend tests, including the logout and rate-limit tests.
- Revocation records currently remain in the database after token expiry; automated cleanup and account-wide revocation remain future work.


## Unreleased - M10 reviewer frontend MVP
- Added a Next.js App Router frontend under frontend/ with sign-in, tenant-scoped review inbox, draft detail, evidence snapshot, editable pending answer, approve/reject controls and review event history.
- Connected the UI to existing FastAPI auth and review endpoints. Access tokens are held in sessionStorage; sign-out calls POST /api/v1/auth/logout.
- Added configurable FastAPI CORS allowlist through CORS_ALLOWED_ORIGINS (default http://localhost:3000) and a preflight test.
- Added a GitHub Actions frontend build workflow.
- No customer messaging is sent. Frontend build passed in GitHub Actions run 51065945807; backend CORS and regression tests passed 55 tests in run 51065945832.
- Remaining: admin member-management UI, component tests, accessibility review, production session strategy and deployment.
undefined

## Unreleased - 2026-12-22
- Added Alembic migration dependency, configuration, model-aware environment and initial schema baseline.
- Added isolated SQLite migration upgrade/check/downgrade regression test.
- Added `AUTO_CREATE_SCHEMA` startup switch; deployments can disable implicit schema creation and use controlled Alembic upgrades.
- Verified Alembic SQLite upgrade, schema check and downgrade in CI (56 backend tests passed); live PostgreSQL migration validation and RLS remain outstanding.


## Unreleased - M9D PostgreSQL row-level security foundation
- Added Alembic revision `0002_postgresql_rls` to enable and FORCE RLS on knowledge sources, chunks, embeddings, answer drafts and review audit events.
- Added transaction-local tenant context sourced from the authenticated database-backed account; policies fail closed when the context is absent.
- Kept SQLite development/test behavior unchanged.
- Added dialect-aware unit tests and a PostgreSQL 16 GitHub Actions integration workflow that applies migrations and tests cross-tenant source read/insert denial with a NOBYPASSRLS runtime role.
- Deployment requires separate migration/runtime roles; the API role must not be superuser, table owner or BYPASSRLS.
- Identity/invitation tables and in-memory tickets are not covered by this RLS revision.
- PostgreSQL CI status is pending verification; no production RLS validation is claimed.
\n\n### M9D validation\n- PostgreSQL 16 migration and RLS integration passed in GitHub Actions run [51076289651](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289651).\n- Backend regression suite passed in run [51076289694](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289694).\n- Production database role/grants review and deployment validation remain outstanding.\n

## Unreleased - M10C BFF/httpOnly-cookie session
- Replaced browser sessionStorage bearer-token storage with same-origin Next.js session routes and a server-side backend proxy.
- Login stores the backend token in an httpOnly, SameSite=Lax cookie and returns only user information to the browser.
- Added session validation and logout routes; logout revokes the backend token and expires the cookie.
- Backend API requests now pass through a same-origin proxy that adds the Authorization header server-side.
- Mutating BFF routes require a matching Origin header.
- Replaced NEXT_PUBLIC_API_BASE_URL with server-only BACKEND_API_URL.
- Frontend build and browser E2E validation are pending. Production HTTPS, CSP and deployment origin/CSRF review remain required.
\n\n### M10C build validation\n- The Next.js production build passed in GitHub Actions run [51076969911](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076969911). Browser E2E validation remains outstanding.\n

## Unreleased - M10D Playwright browser tests
- Added Playwright Chromium test harness for the BFF session and admin workspace.
- Added browser checks for login token secrecy, httpOnly/SameSite cookie flags, session restoration, Web Storage absence, logout, unauthenticated proxy denial and cross-origin mutation rejection.
- Added GitHub Actions workflow that provisions a disposable SQLite-backed API and Next.js frontend.
- CI validation is pending; reviewer decision and invitation flows remain untested.
\n\n### M10D browser validation\n- Core Playwright Chromium tests passed in GitHub Actions run [51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262) (2 tests).\n- Validated cookie-backed login/session restoration, admin member access, logout cookie clearing, unauthenticated proxy denial and cross-origin mutation rejection.\n- Reviewer decision and invitation lifecycle browser coverage remains outstanding.\n

### Combined CI result - code commit d1c7a81
- Backend suite: 58 passed, 1 skipped (run 51078033269).
- PostgreSQL RLS integration passed (run 51078033113).
- Dependency audit workflow passed (run 51078033322).
- Frontend production build passed (run 51078193178).
- Playwright BFF browser tests: 2 passed (run 51078193262).


## Unreleased - M10E reviewer workflow browser coverage
- Added a deterministic pending-draft fixture for the disposable E2E database.
- Added Playwright coverage for selecting a draft, editing/saving its response, approving it, checking the audit timeline and confirming no customer message is sent.
- Updated the browser CI workflow to seed the fixture before tests.
- CI validation is pending; rejection, insufficient-evidence and invitation flows remain outstanding.


## Unreleased - M10F answer-generation evaluation
- Added a 12-case synthetic QA benchmark for supported, unsupported, near-miss and prompt-injection support questions.
- Added an Ollama-backed runner that writes per-case results and reproducibility metadata.
- Added deterministic screening metrics for answerability, abstention, false-answer rate, fact-string coverage, citation overlap, prompt-injection forbidden strings and latency.
- Added offline evaluator tests with a fake provider. Live-model quality and semantic entailment remain unverified.


## Unreleased - M10G expanded browser coverage
- Added insufficient-evidence draft fixture and browser test proving approval is disabled while rejection remains available.
- Added browser coverage for admin invitation creation and explicit no-email-delivery status.
- CI validation is pending; invitation acceptance and expired-session flows remain untested.


- Fixed a reviewer-workspace interaction bug where the success toast overlay blocked the subsequent approve/reject action after saving.


- Made the insufficient-evidence rejection browser locator exact to avoid ambiguity with the “Rejected” status filter.


### M10G validation
- Expanded Playwright Chromium suite passed 4 tests in [run 51337151096](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337151096).
- Backend suite passed 62 tests with 1 skipped in [run 51337150849](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337150849).


### Latest CI snapshot
- Backend suite: 62 passed, 1 skipped ([run 51337417786](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337417786)).
- PostgreSQL RLS integration passed ([run 51337417717](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337417717)).
- Dependency audit passed ([run 51337552782](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337552782)).
- Frontend production build passed ([run 51337150878](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337150878)).
- Expanded Playwright suite passed 4 tests ([run 51337151096](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337151096)).


## Unreleased - M10H live answer-quality evaluation
- Added a GitHub Actions workflow to run the support QA benchmark against Ollama `llama3.2:3b`.
- Added push/PR, weekly and manual triggers; reports and Ollama logs are uploaded as 30-day artifacts.
- No unadjudicated model-quality threshold is used as a CI gate.


## Unreleased - M10I answer-generation evaluation hardening
- Expanded the synthetic support QA dataset to 15 cases (v2), including partial-support and conflicting-evidence scenarios.
- Added per-case expected/predicted escalation labels and aggregate escalation precision, recall, false-escalation and missed-escalation metrics.
- Added citation-presence rate alongside citation overlap metrics.
- Added evaluator regression tests for partial evidence and escalation behavior.
- Fixed the live Ollama benchmark workflow Python import path; the corrected live run is pending.
- Semantic entailment and final quality remain subject to human adjudication.


## Unreleased - M10H/M10J live evaluation and prompt hardening
- Completed the first live Ollama llama3.2:3b benchmark on dataset v2 (15 cases) in run 51338732004 and archived the baseline report under reports/.
- Recorded screening metrics and limitations; the result is not a release pass and semantic entailment is not scored.
- Advanced prompt to support-answer-grounding-v2 with explicit partial-support, conflicting-source, unapproved-document and prompt-injection handling.
- Advanced benchmark to answer-support-qa-v3 and corrected negation-sensitive forbidden-string labels.
- Added prompt contract regression coverage. Latest v3 run is pending.


### M10J regression validation
- Backend: 63 passed, 1 skipped (run 51339671237).
- PostgreSQL RLS integration: passed (run 51339671291).
- Dependency audit: passed (run 51339671221).
- Playwright Chromium: 4 passed (run 51339671366).
- Added a human adjudication worksheet for claim-level answer and citation review.
- Prompt-v2 / dataset-v3 live model evaluation remains in progress.


### Live prompt-v2 comparison
- Archived second live Ollama run on dataset v2 in reports/answer-generation-evaluation-2026-12-23-prompt-v2-v2-dataset.md (run 51339573585).
- Prompt-v2 screening metrics improved on the same synthetic dataset; human adjudication remains mandatory.
- Corrected citation-presence rate to measure only non-abstained answers.


### M10K prompt v3 follow-up
- Archived prompt-v2 / dataset-v3 live evaluation report (run 51339598496).
- Updated grounding instructions to reduce unnecessary abstention on prompt-injection-containing evidence and direct answers supported by explicit policy prerequisites.
- Added prompt regression assertions. Prompt-v3 live rerun is pending.


### M10K regression evidence
- Backend: 63 passed, 1 skipped (run 51340761171).
- PostgreSQL RLS integration passed (run 51340761175).
- Dependency audit passed (run 51340761200).
- Playwright: 4 passed (run 51340761316).
- Prompt-v3 / dataset-v3 live model run remains in progress.


### M10L answer-quality reliability
- Added three-repetition live evaluation and per-case decision/answer/citation consistency reporting.
- Corrected fact coverage so abstentions cannot inflate delivered-answer coverage.
- Archived the prompt-v3 two-run case-level comparison and added unit tests; CI validation pending.


### M10L validation update
- Three-repeat prompt-v3 baseline completed with 100% output consistency but systematic answer-quality failures (run 51355572664).
- Added preliminary case-by-case evidence review.
- Backend: 66 passed, 1 skipped; PostgreSQL RLS and dependency audit passed.
- Added exact prompt and model digest capture to the repeated-run workflow; fingerprinted rerun pending.


### Prompt v4 reliability update
- Prevented unsupported categorical denials based on policy silence.
- Clarified that benign factual content remains usable when malicious instructions appear in the same evidence chunk.
- Added dataset v4 exact-answer guards and separated forbidden-content from injection-specific metrics.
- Added regression tests; live repeated evaluation pending.


### M10L fingerprinted evaluation
- Completed prompt-v3 three-repeat run with exact prompt and model fingerprints; all 45 outputs were identical, while quality failures persisted.
- Prompt-v4 / dataset-v4 repeated evaluation is pending.


### M10L deterministic answer safety
- Added a post-generation gate for unsupported categorical denials and legacy/draft conflicts.
- Added narrow instruction-override-tail sanitization while preserving original evidence snapshots.
- Evaluator now distinguishes raw model output from final safety-gated drafts and reports gate block rate.
- Added unit tests; latest live repeated evaluation pending.


### M10L safety-control CI
- Backend: 73 passed, 1 skipped.
- PostgreSQL RLS and dependency audit passed.
- Three-repeat live evaluation after deterministic safety controls is pending.


### M10L live safety-gate result
- Three-repeat live evaluation completed with 100% consistency and no false answers in final gated outputs on dataset v4.
- Safety gate blocked 33.33% of cases; raw model forbidden-content pass rate was 0.80.
- Required-fact string coverage was 0.5926, so answer completeness remains an open issue.
- Full report: reports/answer-generation-safety-gate-v4-2026-12-23.md.


## M10M - Answer completeness and factual faithfulness screening
- Expanded the synthetic answer QA dataset from 15 to 25 cases and versioned it as `answer-support-qa-v5`.
- Added structured required-fact groups with accepted literal variants to explicitly test numbers, units, scope, time windows, conditions, exceptions and operational steps.
- Added per-case matched/missing fact-group output and aggregate group-coverage and complete-group pass-rate metrics.
- Excluded abstained answers from delivered-answer completeness scores.
- Added regression tests for missing units/scope and abstention-aware group scoring.
- Added M10M reproduction and limitation notes to README and engineering/evaluation/testing/milestone documentation.
- Backend CI passed 75 tests with 1 skipped (run 51393566797), PostgreSQL RLS passed (run 51393566723), and dependency audit completed successfully (run 51393566880); the live three-repeat evaluation is pending.
- Archived the v4 three-repeat result: 100% answerability accuracy, but 58.65% required-fact-group coverage and 31.25% fully complete supported answers (75 observations). See `reports/answer-generation-completeness-evaluation-2026-12-23.md`.
- Upgraded the generation prompt to `support-answer-grounding-v5` to preserve units, scope, conditions, exceptions, time windows and procedural details; added prompt contract assertions.
- Backend suite passed 75 tests with 1 skipped on commit `260baa615ee665084ecbda804c55f16ad8222753`; dependency audit passed. PostgreSQL RLS and browser workflows are pending. V5 live three-repeat evaluation is running (51404227304).
- No semantic-entailment or release-readiness claim is made.

## 2026-12-24 - M10M prompt v5 live evaluation
- Completed three-repeat Ollama benchmark run [51404227304](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404227304) (25 synthetic cases × 3).
- Prompt v5 improved answerability and API-limit formatting, but completeness still fails: 64.78% required fact-group coverage and 40% complete-group pass rate.
- Preserved the failed release decision; customer messaging remains disabled. Detailed results and artifact provenance are in [the completeness report](../reports/answer-generation-completeness-evaluation-2026-12-23.md).

## 2026-12-24

### Added
- Durable tenant-scoped support-ticket persistence, paginated listing, status filtering and validated lifecycle transitions.
- Alembic revisions for the support-ticket table and PostgreSQL RLS policy.
- Interactive fictional-data frontend demo at `/demo`; no external service calls.
- Diverse 1,000-ticket synthetic corpus generator, stratified splits and structural dataset validator.

### Validation
- Backend tests: 77 passed, 1 skipped (run 51556190844).
- PostgreSQL RLS: passed (run 51556190796).
- Synthetic dataset QA: passed (run 51556190833; artifact 17755561859).
- Frontend build: passed (run 51555605930); browser E2E selector fix rerun pending.
- Prompt-v5 answer-completeness quality gate remains failed; customer messaging remains disabled.

### 2026-12-24 - Ticket lifecycle and load exercise
- Added ticket status event history, reason capture and tenant-scoped event API.
- Added Alembic 0005/0006 for event storage and PostgreSQL RLS.
- Added 1,000-ticket API exercise; run 51557282393 passed. Temporary SQLite runner measured 113.39 sequential create requests/sec; see report for limitations.
- Frontend build and browser E2E passed (5/5).

### 2026-12-24 - Authentication throttling
- Added atomic Redis shared fixed-window limits for sensitive auth/invitation POST endpoints.
- Production requires `REDIS_URL` and fails closed if Redis is missing or unavailable; development continues to use process-local limiting.
- Backend tests 80 passed, 1 skipped; dependency audit passed. No Redis instance connected.

### 2026-12-24 - Redis integration verified
- Added an ephemeral Redis 7 integration workflow; real atomic rate-limit counter and Retry-After test passed in run 51558919732.
- Backend tests: 80 passed, 2 skipped; PostgreSQL RLS and dependency audit passed.
- Trusted-proxy review and sustained multi-client concurrency remain open.


### 2026-12-24 - Ticket triage
- Added low/normal/high/urgent priority and optional tenant-validated assignee fields.
- Added reviewer/admin triage endpoint, list filters and structured before/after audit event details.
- Added migration 0007 and API reference. Frontend demo now supports local-only priority and assignment interactions.
- Backend, PostgreSQL RLS, frontend build and dependency audit passed; browser E2E pending.


### 2026-12-24 - Authenticated ticket workspace
- Added live `/tickets` page with ticket creation, queue filters, detail, priority, same-tenant assignment and event history.
- Added protected active-assignee lookup API. Uses same-origin BFF session; no external messaging integration.
- Backend 91 passed, 2 skipped; PostgreSQL RLS, dependency audit, frontend build and browser E2E 7/7 passed.
