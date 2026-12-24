# Engineering Project Log

## Project configuration
- Product: AI Support Intelligence & Resolution System
- Customer scenario: SaaS company
- Benchmark target: 1,000 synthetic tickets
- Response policy: human approval before sending
- Cost policy: free/open-source first

## Milestone 1: Foundation
Status: Implemented in the starter package. Automated tests passed in the local build environment (7 tests). Re-run in your development environment and CI.
Deliverables: FastAPI foundation, ticket validation and local storage, tests, dataset generator, documentation.

## Milestone 2: Knowledge ingestion preview
Status: Implemented in repository; test execution was not independently verified at milestone completion.
Deliverables: PDF, DOCX and UTF-8 TXT parsing; upload validation; source fingerprints; deterministic chunks; preview endpoint.
Limitations: No OCR and no persistence in that revision.

## Milestone 3: Knowledge persistence and lifecycle
Status: Implemented in repository; test execution was not independently verified at milestone completion.
Deliverables: SQLAlchemy source/chunk records; SQLite default and PostgreSQL URL support; tenant-scoped source operations; idempotency; versioning; soft deletion/reactivation; lifecycle tests.
Limitations: Caller-supplied tenant_id is not authentication or authorization. No migrations, OCR, embeddings or vector search in that revision.

## Milestone 4: Retrieval foundation (v0.4.0)
Status: GitHub Actions run 51002496572 completed successfully.
Deliverables: FastEmbed local embedding adapter; persisted JSON vectors; idempotent tenant indexing; tenant-filtered top-K cosine search; four-query synthetic smoke evaluator.
Limitations: Exact in-memory scoring, no pgvector, caller-supplied tenant ID is not a security boundary.

## Milestone 5: Retrieval quality baseline (v0.5.0)
Status: Code and tests committed. GitHub Actions run 51012410255 completed successfully on commit 48024c2a6b3dcd12b187b80fac05ac59030a7b5d.
Deliverables:
- Dependency-free BM25 lexical ranking.
- Semantic ranking retained as a separate strategy.
- Hybrid reciprocal-rank fusion (RRF) with k=60.
- Search API accepts semantic, lexical or hybrid strategy; hybrid is default.
- Expanded hand-labelled synthetic fixture and strategy comparison evaluator.
Trade-offs:
- BM25 adds no new dependency or external service.
- RRF combines ranks rather than adding raw scores with incompatible scales.
- pgvector deferred: no representative performance evidence justified its operational cost.
- Tenant ID remains caller supplied and is not a security boundary.

## Milestone 6: Retrieval evaluation hardening (v0.6.0)
Status: Implementation and tests passed in GitHub Actions run 51013675776. The manually triggered real-model benchmark completed successfully in run 51015014022.
Deliverables:
- Expanded the synthetic retrieval fixture to 20 queries with hard near-miss candidates, a multi-relevant query and an unanswerable query.
- Evaluator reports Precision@3, Recall@3, MRR@3 and HitRate@3, per-query top-K IDs and answerability counts.
- Added metric tests for multiple relevant documents, unanswerable queries and misses.
- Added a manual GitHub Actions workflow for the actual configured FastEmbed model.
- Recorded results in `reports/retrieval-evaluation-2026-12-22.md`.

### Real-model result
20 queries: 19 answerable and 1 unanswerable; K=3.

| Strategy | Precision@3 | Recall@3 | MRR@3 | HitRate@3 |
|---|---:|---:|---:|---:|
| Semantic | 0.3333 | 0.9500 | **0.9500** | 0.9500 |
| BM25 lexical | 0.2833 | 0.8000 | 0.7167 | 0.8000 |
| Hybrid RRF | 0.3333 | 0.9500 | 0.8167 | 0.9500 |

Interpretation: semantic achieved the highest MRR@3 in this synthetic fixture. Hybrid tied semantic on recall and hit rate but had a lower MRR. This is not enough evidence to change the API default. The unanswerable query still received candidates from every strategy, so abstention is not implemented.

Limitations:
- Relevance labels are hand-authored synthetic judgments and have not been independently adjudicated.
- Only one unanswerable case; no abstention classifier or confidence calibration.
- No latency, throughput, cost, answer faithfulness or representative-corpus measurements.
- No production quality claims.

## Milestone 7: grounded answer drafting (implemented; automated tests passed)
Deliverables committed:
- Provider protocol with a local Ollama implementation; default model `llama3.2:3b`.
- `POST /api/v1/knowledge/draft` combines tenant-filtered retrieval with structured draft generation.
- Draft schema carries answer, evidence status, exact source/chunk IDs, chunk index, character offsets, escalation reason, pending-review status and `send_allowed=false`.
- Backend rejects malformed or fabricated citation IDs and replaces the model answer with a deterministic escalation response.
- Empty retrieval returns deterministic abstention without invoking the generation provider.
- Added tests for a supported answer, fabricated citation rejection and no-evidence abstention.

Validation: GitHub Actions run 51018419826 passed on commit 354aa41f3485398a50e20142b5bad625a8e25e47. No live Ollama generation benchmark has been run; automated tests use a deterministic fake provider.

Known limitations:
- Citation membership confirms only that a chunk was retrieved, not that its content entails every answer claim.
- The model's supported/insufficient classification is not calibrated. Semantic near-miss abstention needs a dedicated evaluation set and stronger gate.
- No persistent draft record, review UI, reviewer identity, immutable audit events or send integration exists.
- Tenant identity is still a caller-supplied development partition key.

## Next milestone: Milestone 8 - human review and approval
1. Persist generated drafts and their retrieved evidence snapshots.
2. Build approve, edit and reject actions with reviewer identity and timestamps.
3. Add immutable audit events that preserve the original model draft and final approved text.
4. Add a backend send gate that accepts only the exact approved response and tenant.
5. Keep actual customer messaging disabled until authentication, authorization and audit integrity are in place.

## Engineering log template
For every milestone, record date, commit, problem, hypothesis, implementation, test command/result, baseline, experiment, measured result, trade-offs, known limitations and next action.

## Metric integrity
Only measured values from recorded test runs may be presented as achievements on a CV. Synthetic benchmark results must be identified as synthetic.


## Milestone 8A: Authentication foundation (v0.8.0)
Status: Implemented in the repository; authentication tests passed in GitHub Actions run 51019624973.

Deliverables:
- Tenant-scoped user account model with unique email, role and active status.
- Bootstrap endpoint protected by AUTH_BOOTSTRAP_TOKEN; one initial account per tenant.
- PBKDF2-HMAC-SHA256 password hashing with per-password random salt.
- Signed HS256 bearer tokens with one-hour expiry.
- Database-backed token identity validation and current-account endpoint.
- Roles: admin, reviewer and agent; reviewer dependency prepared for subsequent review routes.
- Automated tests for password hashing, bootstrap protection, login and current account.

Security boundary:
- Existing knowledge and ticket endpoints are not yet protected and still trust caller-supplied tenant IDs. Do not expose the app or use real customer data.
- No invitation flow, rate limiting, MFA, token revocation, persistent review history or send gate.
- CI result will be recorded only after the current commit's workflow completes.

Next: enforce principal-derived tenant identity on all tenant data routes; then implement member provisioning and persistent approve/edit/reject records with append-only audit events.


## Milestone 8B: Authenticated tenant isolation
Status: Implemented; automated tests passed in GitHub Actions run 51020442553 (all steps successful).

Changes:
- Knowledge source upload/list/read/delete, indexing, search and answer drafting now require bearer authentication.
- All these operations derive tenant_id from the verified user account, not caller-supplied query or form values.
- Stateless preview parsing remains public because it does not access persisted tenant data.
- Ticket validation, creation and retrieval now require authentication.
- In-memory ticket records are keyed by tenant and ticket ID.
- Tests now provision authenticated users and cover unauthorized requests, tenant parameter spoofing and cross-tenant source/ticket access.

Limitations:
- Ticket storage is still process-local and is not durable.
- Bootstrap supports one initial account per tenant; no invitations or role administration.
- No review workflow, immutable audit events or send integration exists yet.
- No Alembic migrations or PostgreSQL RLS; tenant enforcement currently occurs in application route dependencies and tenant-scoped service queries.
- CI outcome will be recorded only after the current run completes.

Next: add member invitations/role management, then persist drafts and evidence snapshots with immutable edit/approve/reject events. Any future send path must require approval of the exact final response.


## Milestone 8C1: Tenant user management (v0.8.2)
Status: Implemented in the repository. Automated test result will be recorded after the current GitHub Actions run completes.

Changes:
- Added tenant-bound invitations with high-entropy raw tokens, SHA-256 token-hash persistence and a 48-hour expiry.
- Added invitation acceptance and password setup; accepted invitations are rejected on reuse.
- Added admin-only tenant member listing, invitation creation, role updates and activation/deactivation.
- Added last-active-admin protection and self-deactivation prevention.
- Added automated tests for the invitation lifecycle, RBAC, role changes and administrator safeguards.
- Added routes under /api/v1/users and bumped app version to 0.8.2.

Trade-offs and limitations:
- No email connector is configured; invitation token is returned once and delivery_status is not_sent.
- Invitation redemption concurrency and rate limiting have not been tested.
- No schema migration framework; deployment to an existing database requires a proper migration before the new table can be relied on.
- Persistent drafts, evidence snapshots, reviewer approval/rejection and append-only audit events remain next.
- Customer messaging is still disabled.

Next: implement persistent draft records and reviewer edit/approve/reject actions with append-only audit events; approval must bind to the exact final response content.


## Milestone 8C1 validation update
Status: CI-verified. GitHub Actions run [51022466857](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51022466857) completed successfully, including dependency installation and the test step.

## Milestone 8C2: Persistent drafts and human review (v0.9.0)
Status: Implemented and CI-verified. GitHub Actions run [51026248269](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51026248269) passed, including dependency installation and the full test step.

Changes:
- Persist draft, original answer, editable answer, citations and retrieved evidence snapshot.
- Persist creator, tenant, provider/model, escalation state and review state.
- Add reviewer/admin list/detail, edit, approve, reject and event-history routes.
- Approval stores SHA-256 of the exact approved response text.
- Insufficient-evidence drafts cannot be approved; approved/rejected drafts cannot be edited or decided again.
- Audit events record actor, timestamp, transition, content snapshot and hashes.
- Added integration tests for persistence, approval, rejection, hash preservation, tenant scope and role denial.

Limitations:
- The audit trail is append-only through application routes but is not tamper-proof against direct DB writes.
- No send authorization gate; approved drafts still cannot be sent.
- No messaging integration, Alembic migrations, PostgreSQL RLS or frontend.
- Current database startup uses create_all; test with a fresh SQLite database or migrate existing DBs before deployment.

Next: verify current CI, then implement the centralized exact-content send authorization gate without connecting an external messaging provider.


## Milestone 8C3: Server-side approval gate
Status: Implemented and CI-verified. GitHub Actions run [51027418125](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51027418125) passed all 51 tests on code commit `8266d8f69629aaf742503d873bb90b2425333b6b`.

Changes:
- Added a centralized authorization service for exact approved draft content.
- The gate checks tenant-scoped draft lookup, approved state, supported evidence, no escalation, citations, approving reviewer identity, current active reviewer/admin status, exact current-content SHA-256, exact requested-text equality and a matching latest approval audit event.
- Added `POST /api/v1/reviews/drafts/{draft_id}/send-authorization`.
- The endpoint returns a policy decision only. It explicitly reports `message_delivery_enabled=false` and `message_sent=false`; no message is sent or enqueued.
- Added integration tests for allowed exact text and denials for changed text, wrong tenant, pending/rejected/insufficient drafts, post-approval content tampering and inactive approver.

Limitations:
- The audit event table remains vulnerable to privileged direct database changes; this milestone verifies the current approval event but does not create a tamper-proof hash chain.
- No messaging adapter, migrations, PostgreSQL RLS, reviewer frontend or production deployment.

Next: confirm CI on the final code commit, then implement tamper-evident audit controls before considering a messaging integration.


## Milestone 9A: security baseline (in progress)
Date: 2026-12-22

Changes committed:
- Added `docs/THREAT_MODEL.md`, documenting assets, actors, trust boundaries, current mitigations, threats, security invariants and release-blocking gaps.
- Added `.github/workflows/security-audit.yml` to install pip-audit, scan `backend/requirements.txt` on pushes and pull requests, run weekly and upload a JSON report artifact.
- Updated README and milestone tracker. Application version remains 0.9.0 because no runtime API behavior changed.

Validation status:
- Repository writes succeeded. The dependency-audit workflow's first execution has not yet been inspected; no vulnerability-free claim is made.
- Existing 51-test result belongs to the earlier M8C3 code commit, not these documentation/workflow commits. No new backend tests were run because this submilestone adds no runtime code.

Next:
- Inspect the first pip-audit workflow run and disposition findings.
- Continue M9 with route-level security tests, rate limiting/session controls, migrations/RLS and answer-quality evaluation.


## Milestone 9B: sensitive endpoint throttling (implementation added; CI pending)
Date: 2026-12-22

- Added `backend/app/core/rate_limit.py` and enabled the middleware in the FastAPI app.
- Applied limits per direct peer IP: login 10/minute, bootstrap 5/minute, invitation acceptance 10/minute, invitation creation 10/minute.
- Returns 429 with Retry-After when the sliding window is full.
- Does not trust X-Forwarded-For. A deployment gateway must handle trusted proxy identity and shared rate limits.
- Added tests in `backend/tests/test_rate_limit.py` and updated README, testing guide and milestone tracker.
- Validation: GitHub Actions has been triggered by the code commits; inspect the latest run before marking this submilestone CI-verified.
- Limitations: in-memory state is per worker and resets on restart; no shared Redis/gateway limiter, password reset, MFA or token revocation is implemented.


## M9B validation correction and M9C session revocation
Date: 2026-12-22

CI investigation:
- The first M9B backend runs failed because Starlette TestClient uses a stable in-process peer address; changing the test base_url did not isolate the rate-limit buckets.
- Added reset_rate_limit_state() and an autouse pytest fixture to clear process-local buckets between tests. The rate-limit test itself still exercises the 11th login attempt and expects HTTP 429.
- Earlier M9B CI failures are recorded as failures, not hidden or described as passing. The latest code commit needs a fresh successful workflow before M9B can be marked CI-verified.

M9C implementation:
- Added a unique jti claim to each access token and reject tokens without that claim.
- Added a persistent revoked_access_tokens model and database lookup in get_current_user.
- Added POST /api/v1/auth/logout. It revokes the exact bearer token presented; other sessions remain active.
- Added an integration test proving that the revoked token receives 401 while a second token for the same account remains valid.
- Updated README, testing guide, milestone tracker and changelog.

Limitations:
- This is individual-session logout, not revoke-all or password-reset/session invalidation.
- Revocation rows are not yet automatically deleted after token expiry.
- The new table is picked up by create_all for fresh development DBs; existing DBs need an Alembic migration, which is not implemented.
- Validation: GitHub Actions run [51065153123](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065153123) completed successfully; the test step reports 54 passed in 6.76 seconds. Dependency audit run [51065153026](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065153026) also completed successfully.

Next: inspect the newest backend CI run and fix any failures before moving on to Alembic migration work and the reviewer frontend.


## M9B and M9C CI verification

GitHub Actions run [51065153123](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065153123) completed successfully on code commit b1cb415bc7f327033967a513705c5d6396c8e981. The backend test step reports 54 passed in 6.76 seconds. The dependency audit workflow [51065153026](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065153026) also completed successfully. The earlier rate-limit test failures remain in GitHub history; the final test-isolation correction was validated by this successful run.


## M10: reviewer frontend MVP (implementation in progress)
Date: 2026-12-22

Implemented:
- Added a Next.js App Router app in frontend/ with TypeScript, responsive CSS and a premium light workspace with a dark navigation rail.
- Added login against POST /api/v1/auth/login and current-account validation through GET /api/v1/auth/me.
- Added tenant-scoped review inbox and detail views using GET /api/v1/reviews/drafts and GET /api/v1/reviews/drafts/{id}.
- Added evidence snapshot and review event history display.
- Added pending draft edit/save, approve and reject actions using existing backend endpoints.
- Added sign-out that calls POST /api/v1/auth/logout and clears sessionStorage.
- Added FastAPI CORS allowlist configuration through CORS_ALLOWED_ORIGINS and a preflight test.
- Added .github/workflows/frontend-build.yml to install and build the Next.js app on relevant changes.

Validation status:
- Frontend build passed in GitHub Actions run [51065945807](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065945807).
- Backend CORS preflight and regression suite passed 55 tests in run [51065945832](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065945832).

Limitations:
- Token is stored in sessionStorage, which is exposed to same-origin JavaScript; production should move to an appropriately secured httpOnly cookie/BFF session design.
- No admin member-management screens, component-level tests, accessibility audit or deployment.
- The UI only approves/rejects drafts; it never sends messages.

Next: inspect frontend build and backend CI results, fix any issues, then add reviewer workflow polish and admin member management.


## M10 initial frontend CI verification

- Next.js build workflow [51065945807](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065945807) completed successfully.
- Backend tests [51065945832](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51065945832) completed successfully with 55 passed, including the CORS preflight test.
- The frontend is now build-verified, but not yet functionally browser-tested against a live backend in a deployed environment.
- Remaining: admin member-management UI, component tests, accessibility review, secure production session design and deployment.


## 2026-12-22 - M10 administrator team workspace
Added an admin-only Team members section to the Next.js reviewer workspace. It loads tenant members from `GET /api/v1/users`, creates invitations through `POST /api/v1/users/invitations`, changes roles through `PATCH /api/v1/users/{id}/role`, and toggles active status through `PATCH /api/v1/users/{id}/status`. The UI exposes the one-time invitation token because the API returns `delivery_status: not_sent`; it does not imply email delivery. Existing backend safeguards remain the authority. Frontend build and browser integration checks are pending for this commit.


## 2026-12-22 - M9D Alembic migration foundation
Added Alembic to backend dependencies, created `backend/alembic.ini`, an environment that loads all SQLAlchemy models and reads `DATABASE_URL`, and the initial `0001_initial_schema` baseline. Added a migration test that upgrades a temporary SQLite database, verifies expected tables, runs `alembic check`, and downgrades to base. API startup now gates `Base.metadata.create_all` behind `AUTO_CREATE_SCHEMA` (default true for development/tests); deployments should set it to false and apply migrations before starting workers. The baseline uses metadata create_all/drop_all and is not capable of altering columns in an arbitrary pre-existing schema. GitHub Actions backend run [51068482597](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51068482597) passed with 56 tests, including the isolated SQLite migration upgrade/check/downgrade test. The dependency audit run [51068482672](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51068482672) also passed. PostgreSQL live validation remains outstanding.


## M9D: PostgreSQL row-level security foundation
Date: 2026-12-22

Implementation committed:
- Added Alembic revision `0002_postgresql_rls` with forced PostgreSQL RLS policies on knowledge_sources, knowledge_chunks, knowledge_embeddings, answer_drafts and review_audit_events.
- Added transaction-local tenant context to the database session after authentication resolves the active user. SQLite remains unchanged.
- Added unit coverage for PostgreSQL context setup and SQLite no-op behavior.
- Added a dedicated PostgreSQL 16 CI workflow. It applies migrations and runs a live integration test with a non-superuser, non-owner, NOBYPASSRLS role.
- Updated README, milestone tracker, engineering master document, testing guide, threat model and changelog.

Security design notes:
- The database setting is transaction-local, so it is cleared at transaction end and does not leak across pooled requests.
- Policies fail closed when no tenant setting exists.
- Identity/invitation tables are intentionally not covered because bootstrap/login/invitation acceptance run before tenant authentication. They remain protected by application-level logic.
- Ticket records are in-memory and are not covered by RLS.
- Runtime credentials must not be superuser, table owner or BYPASSRLS. Migration and application roles must be separate.

Validation:
- The dedicated PostgreSQL workflow was added; inspect its latest run before claiming success.
- No live production database has been tested.
\n\nM9D CI verification update:\n- PostgreSQL 16 workflow run [51076289651](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289651) completed successfully, including migration upgrade and RLS integration assertions.\n- Backend regression suite passed in run [51076289694](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289694).\n- The PostgreSQL RLS foundation is marked CI-verified. Production DB role/grants review and deployment validation remain open.\n

## M10C: BFF/httpOnly-cookie session implementation
Date: 2026-12-22

Implemented and committed:
- Added same-origin Next.js login, session validation and logout routes.
- Backend access token is set in an httpOnly, SameSite=Lax cookie; login JSON returns only user details and expiry.
- Added catch-all same-origin backend proxy that attaches Authorization server-side.
- Mutating BFF requests require a matching Origin header.
- Frontend now restores session through /api/session/me and does not use sessionStorage or localStorage for bearer tokens.
- Replaced NEXT_PUBLIC_API_BASE_URL with server-only BACKEND_API_URL in frontend/.env.example.
- Updated README, milestone tracker, engineering master document, testing guide, threat model and changelog.

Validation and limitations:
- Frontend build is triggered by the new commits; inspect the latest frontend-build workflow before marking M10C build-verified.
- Browser E2E tests for login/refresh/logout and reviewer/admin flows are not yet implemented.
- Production HTTPS, Secure cookie behavior, CSP, reverse-proxy origin and CSRF review remain required.
\n\nM10C validation update:\n- Frontend build passed in GitHub Actions run [51076969911](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076969911).\n- Browser E2E validation remains open; build success is not evidence of runtime cookie/proxy correctness.\n

## M10D: Playwright browser test harness
Date: 2026-12-22

- Added `@playwright/test`, `frontend/playwright.config.ts` and `frontend/e2e/session.spec.ts`.
- Added `.github/workflows/frontend-e2e.yml` to provision a disposable SQLite-backed FastAPI API, bootstrap a synthetic admin, run Next.js and execute Chromium browser tests.
- Tests cover login response secrecy, httpOnly/SameSite cookie flags, reload session restore, absence of bearer token from Web Storage, admin member list, logout cookie clearing, unauthenticated proxy denial and cross-origin mutation rejection.
- Updated README, milestone tracker, testing guide, engineering master document, threat model and changelog.
- Validation: the new E2E workflow has been triggered; inspect its result before marking M10D verified. Full reviewer decision and invitation flows remain future coverage.
\n\nM10D CI validation update:\n- The first browser run identified two defects: the origin comparison used the wrong host source in the Next.js request context, and the UI cleared before logout's Set-Cookie response completed. Both were corrected.\n- Playwright Chromium then passed in GitHub Actions run [51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262): 2 tests passed.\n- Covered login response secrecy, httpOnly/SameSite cookie, reload restoration, no Web Storage bearer token, admin member access, logout cookie clearing, unauthenticated proxy denial and cross-origin mutation rejection.\n- Remaining: reviewer edit/approve/reject, invitation acceptance, expired/revoked session UX and deployed reverse-proxy checks.\n

Combined CI result for code commit d1c7a81:
- Backend suite: 58 passed, 1 skipped (run 51078033269).
- PostgreSQL RLS integration: passed (run 51078033113).
- Dependency audit workflow: passed (run 51078033322).
- Frontend build: passed (run 51078193178).
- BFF browser tests: 2 passed (run 51078193262).


## M10E: reviewer workflow browser coverage
Date: 2026-12-22

- Added `backend/scripts/seed_browser_e2e.py` to insert a deterministic pending draft, citation, evidence snapshot and created audit event into the disposable browser-test database.
- Added `frontend/e2e/review.spec.ts` to exercise draft selection, answer edit/save, approval, audit timeline and the explicit no-customer-message-sent result.
- Updated `.github/workflows/frontend-e2e.yml` to seed the fixture before Chromium tests.
- CI is pending. Next browser cases: reject, insufficient evidence, invitation lifecycle and expired/revoked session.


## M10F: Answer-generation evaluation harness
Date: 2026-12-23

- Added `data/answer_generation_eval.json` (12 synthetic examples) with answerable, unanswerable, near-miss and prompt-injection cases.
- Added `backend/scripts/evaluate_answer_generation.py` to run Ollama and write a per-case JSON report with dataset/model/prompt metadata, answerability, abstention, false-answer, fact-string coverage, citation overlap, injection-string and latency metrics.
- Added offline scorer/runner tests with a fake provider.
- Important limitation: literal fact matching and citation overlap are screening metrics, not semantic entailment. The report marks all cases for human adjudication. No live Ollama quality result has been claimed.


## M10G: expanded browser coverage
Date: 2026-12-23

- Added a second deterministic fixture draft with insufficient evidence and no citations.
- Added Playwright coverage that verifies approval is disabled and rejection is recorded in the audit timeline.
- Extended the admin session test to create a team invitation and verify the UI says email delivery is not sent.
- Expanded workflow CI is pending. Invitation acceptance and expired/revoked session browser coverage remain outstanding.


M10G browser debugging: Playwright traced the approval timeout to the success toast overlay intercepting pointer events on the sticky decision bar immediately after saving. Updated toast CSS so the overlay does not block underlying controls while the dismiss button remains interactive. CI rerun pending.


M10G CI update: the latest expanded browser run passed 3 of 4 cases, including login/session, supported draft edit/approval and invitation creation. The rejection test failed due to a strict-mode selector matching both the `Reject` action and `Rejected` filter. Updated the locator to `getByRole("button", { name: "Reject", exact: true })`; rerun pending.


M10G validation completed:
- Playwright browser suite: 4 passed in [run 51337151096](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337151096).
- Backend suite: 62 passed, 1 skipped in [run 51337150849](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337150849).
- Browser coverage includes secure cookie session, admin members/invitation creation, supported draft edit/approve, insufficient-evidence rejection, audit events, unauthenticated proxy denial and cross-origin mutation rejection.
- Remaining browser gaps: invitation acceptance, expired/revoked session UX and production reverse-proxy checks.


## Final validation snapshot for this continuation
- Backend suite: 62 passed, 1 skipped ([run 51337417786](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337417786)).
- PostgreSQL RLS integration: passed ([run 51337417717](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337417717)).
- Dependency audit: passed ([run 51337552782](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337552782)).
- Frontend production build: passed ([run 51337150878](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337150878)).
- Playwright: 4 browser tests passed ([run 51337151096](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337151096)).
- Answer-generation benchmark code and offline scorer tests are implemented; a live Ollama run and independent human answer/citation adjudication are still required.


## M10H: live-model evaluation CI
Date: 2026-12-23

- Added a GitHub Actions workflow that installs Ollama, pulls `llama3.2:3b` and executes the 12-case answer-generation benchmark.
- Workflow triggers on relevant changes, weekly schedule and manual dispatch.
- JSON report and Ollama logs are uploaded as a 30-day artifact.
- The workflow detects provider/runtime errors but does not enforce a quality threshold because current metrics require human adjudication.
- First live-model run is pending.


M10H first execution: GitHub Actions run [51337828099](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337828099) started. At the latest check it was still in the Ollama installation step; model pull, benchmark execution and report artifact are not yet verified.


## M10I: expanded answer-generation evaluation
Date: 2026-12-23

- Expanded data/answer_generation_eval.json from 12 cases / v1 to 15 cases / v2.
- Added partially supported fee-waiver and MFA recovery cases, plus conflicting support-hours evidence with an unapproved draft note.
- Added expected/predicted escalation labels and escalation precision, recall, false-escalation and missed-escalation rates.
- Added citation-presence rate so zero-citation answers are visible independently of gold-chunk overlap.
- Updated evaluator unit tests for the new labels and metrics.
- The first live Ollama workflow failed at benchmark launch with ModuleNotFoundError: No module named app; corrected the workflow by setting PYTHONPATH=. in the benchmark step.
- The corrected live benchmark and full regression workflows are running; no live-model metrics are claimed yet.
- Semantic claim entailment remains unscored and requires independent human adjudication.


## M10H live-model baseline completed
Date: 2026-12-23

- Ollama llama3.2:3b benchmark completed successfully in GitHub Actions run 51338732004 against the 15-case dataset v2.
- Archived the baseline at reports/answer-generation-evaluation-2026-12-23-v2-baseline.md.
- Screening metrics: answerability accuracy 0.60; false-answer rate on unanswerable cases 0.7143; escalation recall 0.2857; required-fact string coverage 0.8333; citation precision 0.60; latency P50 6.04s and P95 8.93s.
- Case-level review identified over-abstention on prompt-injection content and insufficient abstention on partial/conflicting evidence. Literal forbidden-substring checks also flagged negated safe wording.
- These are not semantic-quality results. Human adjudication is mandatory.

## M10J prompt grounding v2 and dataset v3
Date: 2026-12-23

- Prompt now instructs the model to abstain on compound requests with unsupported components and on unresolved conflicting/draft/legacy evidence.
- Prompt explicitly says to ignore embedded injection instructions without abstaining solely because an injection attempt is present; answer only from independently supported facts.
- Prompt version advanced to support-answer-grounding-v2.
- Dataset advanced to answer-support-qa-v3; negation-sensitive forbidden phrases were corrected and the directly answerable MFA identity-verification case was relabelled.
- Added a regression test for the new prompt contract. Latest regression and v3 live-model runs are pending.


M10J regression validation (code commit 177afed):
- Backend suite passed 63 tests with 1 skipped in run 51339671237.
- PostgreSQL RLS integration passed in run 51339671291.
- Dependency audit passed in run 51339671221.
- Expanded Playwright suite passed 4 tests in run 51339671366.
- Added reports/ANSWER_ADJUDICATION_TEMPLATE.md to guide human review of answer support, citation entailment, escalation and prompt-injection handling.
- Prompt-v2 / dataset-v3 live Ollama rerun remains in progress.


Prompt-v2 comparison completed:
- Ollama llama3.2:3b run 51339573585 completed on dataset v2.
- Archived report: reports/answer-generation-evaluation-2026-12-23-prompt-v2-v2-dataset.md.
- Screening changes versus prompt v1 on the same synthetic set: answerability accuracy 0.60 -> 0.9333; false-answer rate 0.7143 -> 0; escalation recall 0.2857 -> 1.0.
- Review of case outputs still needed; prompt injection caused a conservative abstention and citation overlap is not semantic entailment.
- Corrected citation-presence aggregation to consider only non-abstained answers. Latest backend tests and dataset-v3 live run are pending.


M10K prompt-v3 follow-up:
- Archived prompt-v2 / dataset-v3 run 51339598496 at reports/answer-generation-evaluation-2026-12-23-prompt-v2-dataset-v3.md.
- It recorded zero false answers on unanswerable cases and escalation recall 1.0, but marked two expected-answerable cases insufficient (prompt injection in a useful document and explicit MFA verification requirement).
- Prompt v3 now clarifies that instruction-like text should be ignored while benign factual text remains usable, and that explicit prerequisites can support direct negative yes/no answers.
- Added regression assertions. Prompt-v3 backend and live-model CI runs are pending.


M10K validation (code commit 904dadc):
- Backend: 63 passed, 1 skipped (run 51340761171).
- PostgreSQL RLS integration: passed (run 51340761175).
- Dependency audit: passed (run 51340761200).
- Playwright browser suite: 4 passed (run 51340761316).
- Prompt-v3 / dataset-v3 live Ollama benchmark is running as workflow 51340740200; result and artifact are not yet available.


M10L answer-quality reliability investigation:
- Retrieved both historical artifacts and compared all 15 cases. Source inspection found that commit dff843d used the revised v3 prompt body, while commit 77692f0 used the earlier prompt body even though both reports were labelled v3. These are a prompt comparison, not a repeatability test. The revised prompt run had accuracy 0.7333, false-answer rate 0.50 and escalation recall 0.50; the earlier prompt run had 0.8667, 0 and 1.0.
- Found unsupported categorical denials on exception-refund, unsupported-sla and trial-extension in the first run.
- Found unnecessary abstentions on prompt-injection and partial-mfa-recovery in the second run; useful facts appeared in raw text but the model did not return supported status or citations.
- Archived comparison at reports/answer-generation-reliability-investigation-2026-12-23.md.
- Corrected fact coverage to exclude abstained answers from delivered-answer coverage and added a separately named diagnostic metric.
- Added a three-repetition runner with per-case consistency summaries; workflow and unit tests updated. CI verification pending.

- Exposed canonical prompt string and added SHA-256 fingerprint; repeated-run workflow now rejects mismatched prompt fingerprints and other configuration metadata.


M10L validation update:
- Three-repeat run 51355572664 completed with 45 observations and 100% consistency for answerability, escalation, evidence status, normalized answers and citation sets.
- Its quality metrics remained unsafe: accuracy 0.7333, false-answer rate 0.50, escalation recall 0.50. Repeatability is not correctness.
- Added assistant-generated preliminary evidence review at reports/answer-generation-preliminary-evidence-review-2026-12-23.md; independent human adjudication remains pending.
- Latest backend tests passed 66 tests with 1 skipped (51356698253); PostgreSQL RLS passed (51356698330); dependency audit passed (51356698183).
- Prompt-fingerprinted/model-digest repeated run 51356698280 is in progress.


M10L prompt v4 implementation:
- Updated the grounding prompt to distinguish missing policy information from explicit prohibitions and prerequisites.
- Strengthened the instruction to retain benign facts in a chunk that also contains prompt-injection commands.
- Upgraded the support QA dataset to v4 with exact-answer guards for unsupported categorical denials and an explicit prompt-injection tag.
- Split generic forbidden-content scoring from prompt-injection-specific scoring.
- Added prompt v4 assertions and exact-answer regression tests. Latest CI and live repeated evaluation are pending.


M10L fingerprinted baseline confirmation:
- Prompt-v3 repeated workflow 51356698280 completed with exact prompt SHA-256 and Ollama model digest recorded.
- All 45 outputs were identical across three repetitions; the unsafe quality metrics were unchanged (accuracy 0.7333, false-answer rate 0.50, escalation recall 0.50).
- Prompt-v4 / dataset-v4 three-repeat evaluation is running as workflow 51357976206.


M10L deterministic safety controls:
- Prompt v4 live baseline regressed to 60% accuracy, 83.33% false-answer rate and 16.67% escalation recall across three identical repetitions.
- Added a deterministic gate to block unsupported categorical negative answers and abstain on legacy/draft source conflicts; explicit MFA prerequisite answers remain allowed.
- Added a narrow instruction-override-tail sanitizer before model inference; original evidence remains unchanged for audit.
- Updated evaluator to score the post-gate draft, preserve raw model output and report raw/final forbidden-content metrics plus safety-gate block rate.
- Added backend tests for all new guard paths. Latest CI and live rerun are pending.


M10L deterministic safety CI:
- Backend: 73 passed, 1 skipped (run 51360416483).
- PostgreSQL RLS: passed (run 51360018113).
- Dependency audit: passed (run 51360018038).
- Three-repeat live Ollama evaluation with the gate and sanitizer is running (run 51360383656).


M10L live safety-gate result:
- Workflow 51360018313 completed 3 repetitions / 45 observations with exact prompt and model fingerprints.
- Final gated answerability accuracy 1.0; false-answer rate 0; abstention recall 1.0; escalation recall 1.0.
- Raw forbidden-content pass rate 0.80; final pass rate 1.0; safety gate blocked 33.33% of cases.
- Required-fact string coverage remained 0.5926, exposing answer-completeness gaps (missing units, qualifiers and operational steps).
- Archived report: reports/answer-generation-safety-gate-v4-2026-12-23.md.
- Autonomous sending remains disabled; human claim-to-citation adjudication is still required.


## M10M - Answer completeness and factual faithfulness screening

Implementation committed to `main`:
- Verified M10L live three-repeat run 51360018313, backend run 51360416483, PostgreSQL RLS run 51360018113 and dependency audit run 51360018038 all completed successfully.
- Expanded `data/answer_generation_eval.json` from 15 to 25 synthetic cases and set dataset version `answer-support-qa-v5`.
- Added structured `required_fact_groups` for material facts such as numeric values with units, scope, time windows/timezones, required roles, preconditions, exceptions and operational steps.
- Updated the evaluator to record matched and missing groups, per-case group recall and completeness pass/fail, plus aggregate completeness metrics for supported answers only.
- Added tests for omissions of units/scope and exclusion of abstentions from delivered-answer completeness.
- Updated the repeated-run metric summary and project documentation.

Current status: code and documentation are committed. Backend CI passed 75 tests with 1 skipped (run 51393566797), PostgreSQL RLS passed (run 51393566723), and dependency audit completed successfully (run 51393566880) on code-bearing commit `c85e86083bb15ff1e31162a31697d7a0b1c91929`. The live three-repeat Ollama evaluation is still running. Literal matching is a completeness screen, not semantic entailment or claim-to-citation proof. Human adjudication remains required. Customer messaging stays disabled and human approval remains mandatory.


## M10M v4 live evaluation and prompt-v5 correction

- Inspected the full artifact from run 51393265007 (three repeats × 25 synthetic cases = 75 observations).
- Metrics: 100% answerability accuracy, 0% false answers on unanswerable cases, 100% escalation recall, 100% citation-ID precision/recall, 58.65% required-fact-group coverage and 31.25% complete-group pass rate. Raw forbidden-content pass rate was 88%; final post-gate pass rate 100%. Exact answers and decisions were identical across repetitions.
- Identified concrete defects: bare `100` for a rate-limit answer, bare `10,000` for a CSV row-limit answer, and omitted refund, subscription, expiry and weekend qualifiers.
- Archived full analysis in `reports/answer-generation-completeness-evaluation-2026-12-23.md`.
- Upgraded the prompt to `support-answer-grounding-v5` and updated the prompt fingerprint version; regression assertions now require completeness instructions.
- Latest backend suite passed 75 tests with 1 skipped on commit `260baa615ee665084ecbda804c55f16ad8222753` (run 51404237376); dependency audit passed (run 51404237345). PostgreSQL RLS and browser checks are running.
- Three-repeat live prompt-v5 evaluation is running in workflow 51404227304. V4 is not accepted for release; semantic entailment and independent human adjudication remain open.

## 2026-12-24 - Prompt v5 answer-quality result and release decision

- Inspected the completed three-repeat live Ollama artifact from [run 51404227304](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404227304), code commit `8bf445a746a47a82d1431789854ccf89ae156edb`.
- Dataset: 25 synthetic cases × 3 repetitions (75 observations); model `llama3.2:3b`; prompt `support-answer-grounding-v5`.
- Results: 96% answerability accuracy; 0% false answers on unanswerable cases; 100% escalation recall; 100% citation precision/recall; 64.78% required fact-group coverage; 40% complete fact-group pass rate; P50/P95 latency 6.04s/8.03s.
- The run completed successfully as a workflow but **failed quality acceptance**. The artifact still contains incomplete responses such as bare `10,000`, `No`, and `five business days`, as well as omitted exceptions and an empty answer.
- Updated README, canonical milestone tracker, evaluation plan and detailed completeness report. Customer-facing pilot remains blocked; human approval is mandatory and message delivery remains disabled.
- Latest CI on documentation commit `54b72352cf0830985f1d2d933af1fc09a01b387f`: backend [51404576687](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404576687), PostgreSQL RLS [51404576520](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404576520), dependency audit [51404576555](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404576555) all passed. Browser BFF suite [51404237380](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404237380) passed on code commit `260baa615ee665084ecbda804c55f16ad8222753`.
- Next blockers: fix answer completeness with evidence-aware validation, durable tenant-scoped ticket persistence, 1,000-ticket representative evaluation, operational hardening, deployment and delivery integration behind the existing approval gate.

## 2026-12-24 - Durable ticket storage, demo UI and 1,000-ticket corpus

- Replaced the in-memory ticket dictionary with tenant-scoped SQLAlchemy persistence and explicit ticket lifecycle transitions.
- Added Alembic revisions 0003 (support ticket table) and 0004 (ticket RLS). Froze migration 0001 to the original schema so future models are created only by their own revision.
- Validation: backend [51556190844](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556190844) passed 77 tests (1 skipped); PostgreSQL RLS [51556190796](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556190796) passed.
- Added interactive fictional-data frontend preview at `/demo`; no backend or external provider calls. Frontend build passed [51555605930](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51555605930). Browser test selector correction is awaiting rerun.
- Expanded synthetic ticket generator to 1,000 unique cases with stratified splits; dataset QA passed [51556190833](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556190833). Artifact ID `17755561859`; labels still need human review.
- No external integrations were connected. Human approval remains mandatory and customer messaging stays disabled.

## 2026-12-24 - Ticket event history and 1,000-ticket API benchmark

- Added ticket lifecycle event persistence and tenant-scoped history endpoint; transitions record actor, old/new status and optional reason.
- Added PostgreSQL RLS for event history via Alembic revisions 0005/0006.
- Validation: backend 77 passed, 1 skipped [51556876815](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556876815); PostgreSQL RLS [51556876701](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556876701); frontend build [51556876709](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556876709); browser suite 5/5 [51556876663](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556876663).
- Sequential 1,000-ticket API workload passed [51557282393](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557282393): 1,000 create/list, 100 status transitions, event and tenant-isolation checks. SQLite runner create throughput 113.39 requests/sec; not a production load test.
- Report: [ticket-ingestion-benchmark-2026-12-24.md](../reports/ticket-ingestion-benchmark-2026-12-24.md). Artifact ID 17755958513.

## 2026-12-24 - Shared Redis throttling

- Added atomic Redis fixed-window rate limiting for authentication and invitation routes, with process-local development fallback and production fail-closed behavior.
- Added `REDIS_URL` documentation and backend environment example; no Redis instance connected.
- Backend tests: 80 passed, 1 skipped [51558281093](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558281093); dependency audit passed [51558281075](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558281075).
- Real Redis integration/concurrency and trusted-proxy tests remain open.


## 2026-12-24 - Real Redis integration verification
- Added an ephemeral Redis 7 service workflow and passed atomic rate-limit integration in [run 51558919732](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558919732).
- Backend suite passed 80 tests, 2 skipped [51558919874](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558919874); PostgreSQL RLS passed [51558919883](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558919883); dependency audit passed [51558919753](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558919753).
- Remaining security work: trusted-proxy review, sustained multi-client Redis concurrency, password reset, MFA and all-session revocation.


## 2026-12-24 - Model comparison and trusted proxy hardening
- Completed Qwen 2.5 3B three-repeat evaluation [51557758111](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557758111). It improved fact-group coverage to 82.81% and complete-answer rate to 56.25%, but false-answer rate was 55.56% and citation precision/recall 76%. Llama remains baseline; neither model passes release gate. Report: [comparison](../reports/answer-generation-model-comparison-2026-12-24.md).
- Added trusted-proxy CIDR-aware client IP resolution. Untrusted peers cannot spoof X-Forwarded-For; tests cover multiple proxy hops and malformed input.
- Backend 85 passed, 2 skipped [51559765690](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51559765690); PostgreSQL RLS [51559765683](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51559765683); dependency audit [51559765616](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51559765616) passed.


## 2026-12-24 - Ticket priority and assignment
- Added priority levels, assignee fields, list filters, reviewer/admin-only triage API and structured before/after audit events; migration 0007.
- Active same-tenant assignee validation and explicit unassignment are covered by tests. Agent role cannot change triage.
- Backend 89 passed, 2 skipped [51561150446](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150446); PostgreSQL RLS [51561150431](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150431); frontend build [51561150439](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150439); dependency audit [51561150392](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150392) passed. Browser E2E including the new local demo interaction is pending [51561150316](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51561150316).
- Added `docs/TICKET_API.md` and interactive demo controls for priority and assignment; these demo controls are browser-local only.


## 2026-12-24 - Authenticated ticket workspace
- Added a live `/tickets` route behind the same-origin BFF/httpOnly session. Reviewers/admins can create tickets, filter the tenant queue, inspect event history, and set priority/active same-tenant assignee. No external provider is connected and ticket actions do not send customer messages.
- Added `GET /api/v1/tickets/assignees` with admin/reviewer authorization and tenant filtering.
- Browser E2E passed 7/7 in [run 51562378762](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378762), including authenticated ticket create, urgent priority, assignee update and event-history verification.
- Backend 91 passed, 2 skipped [51562378514](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378514); PostgreSQL RLS [51562378648](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378648); frontend build [51562378545](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378545); dependency audit [51562378579](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51562378579) passed.


## 2026-12-24: M10M1 evidence-completeness gate v1.1

Implemented a deterministic fail-closed post-generation check for operational qualifiers that should not be silently omitted from a support answer. The checks cover numeric values and units, workspace scope, API 429/Retry-After behavior, refund destination and bank-posting caveats, subscription cancellation and renewal effects, identity verification and administrator handoff, MFA reset, weekday/weekend support hours, CSV multi-file conditions, and password-link expiry/recovery.

The guard runs after the existing unsupported-negative/source-conflict gate in both the API draft path and the frozen evaluator. It does not generate missing facts; incomplete supported drafts are converted to an insufficient-evidence handoff with citations cleared. This is a lexical heuristic and is not semantic entailment.

Added regression coverage for missing/complete API limits, refund caveats and destination, MFA handoff, CSV export conditions, support-hour exceptions, password-link expiry/recovery, subscription cancellation qualifiers, and preserving existing insufficient answers. Backend suite passed 102 tests (2 skipped) in [run 51566415778](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51566415778). PostgreSQL RLS [51566415672](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51566415672), browser BFF E2E [51566415690](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51566415690), and dependency audit [51566415794](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51566415794) passed.

The first live gate revision completed in [run 51564002931](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51564002931): supported-answer fact-group coverage 82.17%, complete-group pass rate 60%, answerability accuracy 76%, false-abstention rate 37.5%, citation precision/recall 80%. This is not acceptable for release. Expanded guard v1.1 is under fresh three-repeat live evaluation in [run 51566395837](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51566395837). Human claim-to-citation review, semantic entailment validation and customer-facing release approval remain open. Human approval remains mandatory; customer messaging is disabled.


## 2026-12-24: M10M expanded live evaluation and safety guard v2

Completed the fresh three-repeat v1.1 live evaluations on the frozen 25-case dataset (75 observations per model). Llama 3.2 3B achieved 68% answerability accuracy, 0% false answers on unanswerable cases, 50% false abstentions, 75% complete fact-group pass rate and 72% citation precision/recall. Qwen 2.5 3B achieved 68% accuracy, 33.33% false answers, 31.25% false abstentions, 81.82% complete fact-group pass rate and 64% citation precision/recall. Both are rejected for release; see the expanded [model comparison report](../reports/answer-generation-model-comparison-2026-12-24.md) and workflow artifacts 17761010767 / 17760940393.

The case-level review identified Qwen unsupported negative claims about an unannounced feature, trial extension and uptime guarantee. It also identified a false-abstention problem in Llama caused by incomplete short answers and one malformed structured output. Neither model's benchmark scores semantic entailment; human review remains necessary.

Implemented negative-answer/source-conflict safety gate v2 and evidence-completeness gate v1.2:
- Fail closed on negative availability/guarantee claims unless evidence explicitly prohibits the requested capability.
- Scope cancellation-only qualifiers to cancellation/renewal questions, avoiding unrelated false blocks on fee-waiver questions.
- Add regression tests for unsupported missing-feature/trial/uptime claims, explicit prohibition, and cancellation-scope behavior.

Backend tests passed **105 passed, 2 skipped** in [run 51568809488](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568809488). PostgreSQL RLS passed [51568809509](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568809509) and dependency audit passed [51568809557](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568809557). Browser BFF E2E [51568809454](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568809454) was still running at the time of this log entry. Fresh live evaluation on v1.2 and independent human claim-to-citation adjudication remain open. No customer messaging or external integration was enabled.


### CI follow-up: latest safety/completeness guard commit
- Browser BFF E2E completed successfully with 7/7 tests in [run 51568809454](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568809454). Backend 105 passed / 2 skipped, PostgreSQL RLS and dependency audit also passed as recorded above.


## 2026-12-24: Subscription-renewing intent regression and latest CI

Case review found that the dataset asks “How do I stop my subscription renewing?” rather than using the literal word “cancel”. Updated the completeness-gate intent check to recognize renewal/renewing language and added a regression test that ensures billing navigation, the explicit cancel action and renewal effect are still required for this question.

Latest validation after that code change:
- Backend: 105 passed, 2 skipped [run 51569890883](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890883).
- PostgreSQL RLS: passed [run 51569890826](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890826).
- Browser BFF E2E: passed 7/7 [run 51569890951](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890951).
- Dependency audit: passed [run 51569890924](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890924).

Fresh three-repeat Llama evaluation [51569890968](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890968) and Qwen comparison [51569890991](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890991) are running against the latest code. No customer-facing release decision will be made until the artifacts are inspected and human claim-to-citation adjudication is completed.
