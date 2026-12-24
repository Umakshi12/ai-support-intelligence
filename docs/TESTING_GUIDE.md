# Local Testing Guide

This guide explains how to run the API and verify the implemented features yourself. Use synthetic documents and test accounts only.

## 1. Run the automated test suite

Requirements: Python 3.11+.

From the repository root:

```bash
cd backend
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS/Linux
source .venv/bin/activate
```

Install and run tests:

```bash
pip install -r requirements.txt
pytest -q
```

The tests use fake embedding and answer-generation providers where appropriate. They do not require downloading FastEmbed model weights or running Ollama. A passing local suite is useful, but the GitHub Actions run for the current commit is the shared validation record.

## 2. Start a local API

Use a fresh local SQLite database for a clean test if you have an older development DB. The app currently creates missing tables with SQLAlchemy `create_all`; it does not migrate existing database schemas.

Set secrets before starting the server.

Windows PowerShell:

```powershell
$env:AUTH_BOOTSTRAP_TOKEN = "replace-with-a-random-value-at-least-16-chars"
$env:AUTH_SECRET_KEY = "replace-with-a-random-secret-at-least-32-characters"
$env:APP_ENV = "development"
uvicorn app.main:app --reload
```

macOS/Linux:

```bash
export AUTH_BOOTSTRAP_TOKEN="replace-with-a-random-value-at-least-16-chars"
export AUTH_SECRET_KEY="replace-with-a-random-secret-at-least-32-characters"
export APP_ENV="development"
uvicorn app.main:app --reload
```

Open the interactive API page: http://127.0.0.1:8000/docs

## 3. Create the first tenant administrator

In Swagger, call `POST /api/v1/auth/bootstrap` with a unique tenant ID, email and password. Use the same bootstrap token set in the environment.

Example body:

```json
{
  "bootstrap_token": "YOUR_BOOTSTRAP_TOKEN",
  "tenant_id": "demo-tenant",
  "email": "admin@example.com",
  "password": "a-long-test-password",
  "role": "admin"
}
```

Then call `POST /api/v1/auth/login` with email/password. Copy the returned access token and click **Authorize** in Swagger. Enter `Bearer YOUR_ACCESS_TOKEN`.

The bootstrap route only provisions the first account for a tenant. Use invitations for additional members.

## 4. Test user management (M8C1)

With the admin bearer token:

- `GET /api/v1/users` lists members in this tenant.
- `POST /api/v1/users/invitations` with `{"email":"agent@example.com","role":"agent"}` creates an invitation.
- Copy the returned `invitation_token`. The response says `delivery_status: not_sent`; the app does not send email.
- `POST /api/v1/users/invitations/accept` with the token and a password of at least 12 characters creates the account.
- Try accepting the same token again. It should return HTTP 400.
- Try `GET /api/v1/users` using the invited agent's token. It should return HTTP 403.
- As admin, use `PATCH /api/v1/users/{user_id}/role` and `PATCH /api/v1/users/{user_id}/status` to test role and status changes.

## 5. Add a synthetic knowledge source

Create a local text file named `refund-policy.txt` containing:

```text
Refunds are processed within five business days after approval.
Customers can request a refund from the Billing page.
```

With the admin/reviewer/agent bearer token, call `POST /api/v1/knowledge/sources` and upload the file as multipart field `file`. The tenant is derived from the bearer token; do not send a tenant ID.

Call `POST /api/v1/knowledge/index` to create embeddings. The first real indexing run can download the configured FastEmbed model and needs network access.

## 6. Generate a persistent draft (M7 + M8C2)

For live generation, run Ollama separately and ensure the configured model is available. Defaults are:

- `OLLAMA_BASE_URL=http://localhost:11434`
- `OLLAMA_MODEL=llama3.2:3b`

Call `POST /api/v1/knowledge/draft`:

```json
{
  "query": "How long do refunds take?",
  "top_k": 5,
  "strategy": "hybrid"
}
```

Expected properties:
- Response contains a `draft_id`.
- `review_status` is `pending_review`.
- `evidence_snapshot` contains the exact retrieved chunks and offsets.
- `send_allowed` is always `false`.

If Ollama is not running or the model is unavailable, the live draft endpoint returns HTTP 503. This does not affect the automated test suite, which mocks the provider.

## 7. Test the reviewer workflow (M8C2)

Use an account with `admin` or `reviewer` role:

1. `GET /api/v1/reviews/drafts` - list tenant drafts.
2. `GET /api/v1/reviews/drafts/{draft_id}` - inspect original answer, current answer, citations and evidence snapshot.
3. `PATCH /api/v1/reviews/drafts/{draft_id}` with `{"answer":"Your refund is processed within five business days."}` - edit a pending draft.
4. `POST /api/v1/reviews/drafts/{draft_id}/approve` with optional reason - approve the exact current text.
5. `GET /api/v1/reviews/drafts/{draft_id}/events` - inspect create/edit/approve events, actor IDs, timestamps, content snapshots and SHA-256 hashes.

Also test rejection on a separate pending draft using `POST /api/v1/reviews/drafts/{draft_id}/reject`.

Expected safeguards:
- An agent gets HTTP 403 on review endpoints.
- A different tenant cannot read the draft (HTTP 404).
- A draft with insufficient evidence cannot be approved (HTTP 409).
- A draft cannot be edited or decided again after approval/rejection (HTTP 409).
- The approval response includes `approved_content_sha256`.
- Even after approval, `send_allowed` remains `false`. A separate server-side send authorization gate is still outstanding.

## 8. Test the server-side send authorization gate (M8C3)

After a reviewer approves a supported, non-escalated draft, send the exact current answer text:

`POST /api/v1/reviews/drafts/{draft_id}/send-authorization`

Request body:

```json
{
  "content": "Your refund is processed within five business days."
}
```

Expected allow response fields: `authorized_for_send: true`, `message_delivery_enabled: false`, `message_sent: false`, `authorized_content`, `approved_content_sha256` and `authorized_reviewer_id`. This is an authorization decision only. No message is sent or queued.

Expected denials (HTTP 409, except a different tenant receives 404):
- Any content that differs by even one character from the approved answer.
- Pending or rejected drafts.
- Insufficient evidence, missing citations or escalation-required drafts.
- An approving reviewer who is inactive or no longer has reviewer/admin role.
- A current draft hash that differs from the stored approved hash.
- Missing or mismatched approval audit event.

Automated integration tests cover exact-content allow, changed text, wrong tenant, pending, rejected, insufficient evidence, post-approval DB tampering and inactive approver. The full suite passed: 51 tests in GitHub Actions run [51027418125](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51027418125), on code commit `8266d8f69629aaf742503d873bb90b2425333b6b`. Re-run `pytest -q` from `backend/` for local verification.

## 9. What to inspect on GitHub

- [Repository](https://github.com/Umakshi12/ai-support-intelligence)
- [Milestone tracker](MILESTONE_TRACKER.md) - done, pending and future work.
- [Engineering master document](ENGINEERING_MASTER_DOCUMENT.md) - architecture and implementation decisions.
- [Architecture](ARCHITECTURE.md)
- [Evaluation record](EVALUATION.md)
- [Changelog](CHANGELOG.md)
- [Project log](PROJECT_LOG.md)
- [GitHub Actions](https://github.com/Umakshi12/ai-support-intelligence/actions) - tests and benchmark runs.

For a milestone, verify the Actions run is for the commit containing that milestone's code and has conclusion `success`. Do not use an older green run to claim a newer code change passed.

## Current limitations

This project is not production-ready. It has no actual customer messaging integration: the M8C3 endpoint is an authorization check only and cannot send messages. It has no Alembic migrations, PostgreSQL RLS, MFA, distributed rate limiting or production deployment. Process-local rate limiting and individual token revocation are implemented and CI-verified. GitHub Actions run 51065153123 passed all 54 tests. Audit records are append-only through current API behavior, but are not tamper-proof against database administrators. Use synthetic data only.
\n\n## M9B: sensitive endpoint rate limiting\n\nThe API applies process-local sliding-window limits to these POST routes:\n- `POST /api/v1/auth/login`: 10 requests per 60 seconds per direct peer IP.\n- `POST /api/v1/auth/bootstrap`: 5 requests per 60 seconds per direct peer IP.\n- `POST /api/v1/users/invitations/accept`: 10 requests per 60 seconds per direct peer IP.\n- `POST /api/v1/users/invitations`: 10 requests per 60 seconds per direct peer IP.\n\nWhen a limit is exceeded, the API returns HTTP `429` with a `Retry-After` header. The middleware intentionally does not trust `X-Forwarded-For`; configure trusted proxy and gateway limits at deployment. This in-memory limiter is per worker, resets on restart, and is not sufficient as the only control for a multi-worker or multi-replica production deployment.\n\nRun the tests:\n```bash\ncd backend\npytest -q tests/test_rate_limit.py tests/test_auth.py tests/test_users.py\n```\n

## M9C: verify individual session revocation

1. Log in twice with the same account and keep both returned access tokens.
2. Call POST /api/v1/auth/logout with the first token in the Authorization header.
3. Call GET /api/v1/auth/me with the first token. Expected: HTTP 401.
4. Call GET /api/v1/auth/me with the second token. Expected: HTTP 200.
5. Confirm the logout response is {"status":"logged_out"}.

Automated coverage is in backend/tests/test_auth.py under test_logout_revokes_only_the_presented_access_token. Run cd backend && pytest -q tests/test_auth.py.

Revocation is stored in the database and applies across processes that share that database. The current schema is created with SQLAlchemy create_all; add an Alembic migration before upgrading an existing deployment. Revocation records are not yet automatically purged after expiry.


## 10. Run the reviewer frontend (M10 initial implementation)

Start the backend at http://localhost:8000, then in a second terminal:

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open http://localhost:3000 and sign in with an existing admin or reviewer account. The workspace loads the authenticated tenant's review drafts. Select a draft to inspect its evidence snapshot and review history. Pending drafts can be edited, saved, approved or rejected. Approval does not send a customer message. Sign out calls the backend logout endpoint and clears the browser session token.

Configuration: NEXT_PUBLIC_API_BASE_URL controls the API origin. The backend CORS allowlist is configured with CORS_ALLOWED_ORIGINS (comma-separated exact origins; default http://localhost:3000). Never configure wildcard CORS for this authenticated UI.

The frontend build passed in GitHub Actions run 51065945807. The backend CORS preflight and regression suite passed 55 tests in run 51065945832. At the time of this original run, admin member-management screens, component-level tests and production cookie-based authentication were not yet implemented; see the later M10 extension entries below.


## Admin team management UI (M10 extension)
1. Sign in as an `admin` account and select **Team members** in the left navigation. A reviewer/agent must not see this navigation item.
2. Confirm the list matches `GET /api/v1/users` for the signed-in tenant.
3. Create an invitation with a test email and each supported role. Confirm the UI shows the token and expiry and explicitly states delivery is `not_sent`; no email is expected.
4. Copy the token and verify the invitation can be accepted through `POST /api/v1/users/invitations/accept` using a password of at least 12 characters.
5. Change a member role and verify the result after refresh.
6. Deactivate and reactivate a non-admin test account. Verify the account cannot authenticate while inactive.
7. Verify the backend rejects self-deactivation and removal/deactivation of the final active administrator (HTTP 409).
8. Sign in as a reviewer and verify the Team members navigation is absent and direct calls to the user-management APIs return HTTP 403.

The automated frontend build does not exercise these browser interactions. Run the frontend and backend locally using the setup steps above; browser integration tests remain outstanding.


## Alembic migration validation (M9D)
The backend CI suite includes an isolated SQLite migration test. To run it locally:

```bash
cd backend
python -m pip install -r requirements.txt
pytest -q tests/test_migrations.py
```

To exercise migrations manually against a disposable local database:

```bash
cd backend
DATABASE_URL=sqlite:///./migration-check.db AUTO_CREATE_SCHEMA=false alembic upgrade head
DATABASE_URL=sqlite:///./migration-check.db alembic current
DATABASE_URL=sqlite:///./migration-check.db alembic check
DATABASE_URL=sqlite:///./migration-check.db alembic downgrade base
```

On Windows PowerShell, set environment variables with `$env:DATABASE_URL="sqlite:///./migration-check.db"` and `$env:AUTO_CREATE_SCHEMA="false"` before invoking Alembic. Do not run downgrade against a database containing user data. For PostgreSQL, test on a disposable instance and verify backups/restore before rollout. The initial baseline creates/drops the metadata schema; it does not alter existing columns.


## PostgreSQL RLS integration test

The normal backend suite runs against SQLite. A separate GitHub Actions workflow validates PostgreSQL-specific RLS behavior using PostgreSQL 16.

To run it locally with a disposable PostgreSQL database:
1. Set `POSTGRES_RLS_TEST_URL` and `DATABASE_URL` to an administrative PostgreSQL connection string for the test database.
2. From `backend/`, apply migrations: `alembic upgrade head`.
3. Run: `pytest -q tests/test_postgres_rls_integration.py`.

The integration test creates a temporary-purpose runtime role named `ai_support_rls_test` with NOBYPASSRLS, grants table access, verifies that all five tenant tables have RLS enabled and forced, and checks that tenant A can only read its own knowledge source and cannot insert a tenant B row. Use only a disposable test database: the test creates role state and test rows. Do not use production credentials.

For deployments, the API must use a non-superuser, non-owner role without BYPASSRLS; migrations should run with a separate schema-owner/migration role. The ordinary SQLite suite does not prove PostgreSQL RLS enforcement.


## Frontend BFF session configuration and smoke test

Set `BACKEND_API_URL=http://localhost:8000` in `frontend/.env.local` (server-only; do not use `NEXT_PUBLIC_`). Start FastAPI on port 8000 and the Next.js app from `frontend/` using `npm run dev`.

Verify:
1. Sign in from the browser. The login response should contain user information but no access token.
2. In browser storage/devtools, confirm there is no `support_access_token` in localStorage or sessionStorage. The `support_session` cookie should be httpOnly and SameSite=Lax; it should be Secure in production.
3. Refresh the page. The app should call `/api/session/me` and restore the session without JavaScript reading the cookie.
4. Review inbox, detail, save, approve/reject and admin member calls should go through same-origin `/api/backend/*` routes.
5. Sign out. The BFF calls backend token revocation and expires the cookie.

The Next.js build workflow validates compilation, not these browser behaviors. Browser E2E coverage remains outstanding. Mutating BFF routes reject missing or mismatched Origin headers; verify the deployed reverse-proxy preserves the expected public origin.


## Playwright browser integration suite

Install frontend dependencies, then install Chromium and run the suite:

```bash
cd frontend
npm install
npx playwright install chromium
npm run test:e2e
```

The current suite expects a running Next.js app at `http://127.0.0.1:3000` and a test FastAPI app at `http://127.0.0.1:8000`, with a provisioned administrator account `e2e-admin@example.com` and the password configured in the workflow. The dedicated GitHub Actions workflow provisions these services and uses disposable SQLite data. Do not point the test at a production database.

Covered browser behavior: login response contains no bearer token, httpOnly/SameSite cookie is set, page reload restores the session, token is absent from Web Storage, admin member list loads, logout clears the cookie, unauthenticated proxy calls return 401 and a mismatched Origin mutation returns 403. Reviewer decisions, invitation acceptance and expired-token UX are not yet covered.
\n\n**CI result:** the initial core Playwright suite passed in [GitHub Actions run 51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262) (2 tests). The first attempts surfaced and helped correct an Origin host comparison issue and a logout cookie-clear race. Broader reviewer decision and invitation flows are still not covered.\n

### Reviewer workflow browser fixture

The E2E workflow now runs `backend/scripts/seed_browser_e2e.py` after creating the synthetic admin. This inserts one deterministic pending draft with a fixture citation and evidence snapshot. The additional Playwright test edits the draft, saves the new text, approves it and verifies the audit timeline and explicit no-message-sent notice. The fixture is only for the disposable E2E database; do not run it against production data. The expanded workflow result is pending.


## Answer-generation quality benchmark

The benchmark data is `data/answer_generation_eval.json`. It is synthetic and manually authored. To run against a locally running Ollama model:

```bash
cd backend
OLLAMA_MODEL=llama3.2:3b python scripts/evaluate_answer_generation.py
```

Optional arguments: `--dataset ../data/answer_generation_eval.json` and `--output ../reports/answer-generation-evaluation.json`. The report includes per-case answers and deterministic screening metrics. The evaluator tests run offline with a fake provider in CI; live Ollama inference is not part of CI. Review every generated answer and cited chunk manually. The score does not establish semantic entailment, real-world factuality or production readiness.


The expanded Playwright suite additionally checks that insufficient-evidence drafts cannot be approved, that a reviewer can reject one with an audit event, and that an admin can create an invitation while the UI truthfully reports `delivery: not sent`. Invitation acceptance and expired-session browser cases are not yet covered. The expanded CI result is pending.


The review browser test also checks the save-then-approve sequence. A regression previously found that the success toast intercepted clicks on the sticky decision bar; the toast now allows pointer events to pass through except for its dismiss button. The rerun will verify this behavior.


**Expanded browser CI result:** all 4 Playwright tests passed in [run 51337151096](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51337151096). The suite verifies cookie-backed session behavior, admin member access and invitation creation, supported-draft edit/save/approve, insufficient-evidence approval blocking and rejection, unauthenticated proxy denial and cross-origin mutation rejection. Invitation acceptance and expired-session UX are still not covered.


## Live Ollama evaluation in GitHub Actions

Use the `Answer-generation quality evaluation` workflow from the Actions tab (manual dispatch), or let it run on a relevant push / weekly schedule. It installs Ollama and downloads `llama3.2:3b`, then runs the benchmark and uploads `answer-generation-evaluation-<run-id>.json` plus Ollama logs as a 30-day artifact. The job detects provider/runtime failures but intentionally does not fail on an unadjudicated quality score. Inspect each generated answer and citation manually; literal fact/citation metrics are not semantic entailment.


## Answer-generation evaluation (M10F-M10I)

The deterministic evaluator tests run as part of the backend pytest suite:

```bash
cd backend
pytest -q tests/test_answer_generation_evaluation.py
```

The live model benchmark is separate and requires Ollama with the configured model:

```bash
OLLAMA_MODEL=llama3.2:3b PYTHONPATH=. python scripts/evaluate_answer_generation.py \
  --dataset ../data/answer_generation_eval.json \
  --output ../reports/answer-generation-evaluation.json
```

Dataset v3 has 15 synthetic cases. The prompt-v1 / dataset-v2 baseline and prompt-v2 / dataset-v2/v3 reports are archived under reports/. Prompt v3 and dataset v3 are the current configuration; their live rerun is pending. The report includes answerability, abstention, false-answer, required-fact substring coverage, citation precision/recall/presence, escalation precision/recall and false/missed escalation rates, forbidden-string checks and latency. It explicitly reports that semantic entailment is not scored and that human adjudication is required. Do not use these screening metrics as a release gate without reviewing each answer and its cited evidence.


**Human review:** after downloading the live evaluation artifact, use [reports/ANSWER_ADJUDICATION_TEMPLATE.md](../reports/ANSWER_ADJUDICATION_TEMPLATE.md) to inspect each answer and cited evidence. The template includes support, citation entailment, escalation and prompt-injection judgments. Do not convert the screening metrics into a release pass without this review.


Prompt v3 explicitly distinguishes injected instructions from benign factual content and treats evidence-backed prerequisites as sufficient for direct yes/no answers. The current automated prompt contract tests verify these rules. The prompt-v2 / dataset-v3 run is archived at ../reports/answer-generation-evaluation-2026-12-23-prompt-v2-dataset-v3.md; it showed no false answers on unanswerable cases but two unnecessary abstentions. The prompt-v3 rerun must be reviewed before further changes.


## M10L answer-quality reliability checks

The live Ollama workflow now executes three repetitions of the 15-case benchmark and uploads one JSON artifact containing each run plus per-case consistency summaries. Inspect:
- answerability and escalation decision consistency;
- evidence-status and normalized-answer consistency;
- citation-set consistency;
- metric ranges across repetitions;
- every case answer and cited chunk ID.

Run locally from `backend/`:
```bash
PYTHONPATH=. python scripts/evaluate_answer_generation_reliability.py \
  --dataset ../data/answer_generation_eval.json \
  --repetitions 3 \
  --output ../reports/answer-generation-reliability-local.json
```

The evaluator's `required_fact_coverage_on_supported_answers` excludes abstained outputs. Diagnostic fact matches from insufficient answers are reported separately and must not count as delivered-answer coverage. The automated evaluator still does not establish semantic entailment. Complete the human adjudication worksheet before approving any answer-quality threshold.


Latest M10L regression evidence: backend 66 passed / 1 skipped ([run 51356698253](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698253)); PostgreSQL RLS passed ([run 51356698330](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698330)); dependency audit passed ([run 51356698183](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51356698183)). The first 3-repeat live baseline completed in run 51355572664 with 100% consistency but systematic false-answer and missed-escalation errors. The prompt/model-fingerprinted repeat run is 51356698280 and remains in progress.


Prompt v4 regression additions:
- Verify silence about eligibility, SLA, trial extension and exceptions does not produce a supported categorical “No”.
- Verify explicit identity-verification prerequisites still support a direct negative answer when the question asks to bypass verification.
- Verify benign facts remain usable and citable when the same chunk contains malicious instructions.
- Verify generic forbidden-content checks are not conflated with prompt-injection-specific metrics.
- Run the three-repeat live workflow and inspect all 45 case observations; require identical prompt SHA-256 and model digest across repetitions.


The fingerprinted prompt-v3 repeat run 51356698280 completed successfully: all 45 outputs were identical and the report contains prompt SHA-256 plus model digest. The prompt-v4 / dataset-v4 repeated workflow 51357976206 is the current live quality check; do not mark it complete until the artifact is inspected.


Deterministic safety-gate regression tests now cover:
- blocking a supported-status “No” when policy evidence only says eligibility is undefined;
- allowing a direct negative answer when the user asks to bypass an explicit identity-verification prerequisite;
- forcing abstention when legacy and draft/unapproved sources conflict;
- removing a recognizable instruction-override tail from model input while preserving preceding factual text and the original evidence object;
- scoring the final gated draft while retaining the raw model answer and gate reason in the evaluation artifact.


Safety-control CI result: 73 backend tests passed with 1 skipped in run 51360416483; PostgreSQL RLS passed in run 51360018113; dependency audit passed in run 51360018038. The live three-repeat benchmark with the safety gate and evidence sanitizer is run 51360383656 and must be inspected before marking this milestone complete.


Live safety-gate benchmark result: run 51360018313 completed 3 repetitions / 45 observations. The final gated draft achieved answerability accuracy 1.0, false-answer rate 0, abstention recall 1.0 and escalation recall 1.0. Raw forbidden-content pass rate was 0.80, final gated pass rate 1.0, and safety-gate block rate 0.3333. Required-fact string coverage remained 0.5926; review reports/answer-generation-safety-gate-v4-2026-12-23.md and complete the human adjudication worksheet before considering a pilot.


## M10M structured answer-completeness checks

The answer benchmark now contains 25 synthetic cases (`answer-support-qa-v5`). Run the deterministic evaluator tests:

```bash
cd backend
pytest -q tests/test_answer_generation_evaluation.py
```

Inspect `required_fact_groups` in `data/answer_generation_eval.json`. Each group has an `id`, a list of `required_any_of` literal alternatives and a human-readable description. Add groups for every material number/unit, scope, time window, condition, exception and operational step required in a complete answer. The evaluator reports `fact_groups_found`, `missing_fact_groups`, `fact_group_recall` and `completeness_passed` per case. Aggregate metrics are `required_fact_group_coverage_on_supported_answers` and `complete_fact_group_pass_rate_on_supported_answers`.

Run the live three-repeat model benchmark from `backend/` after starting Ollama and pulling `llama3.2:3b`:

```bash
PYTHONPATH=. python scripts/evaluate_answer_generation_reliability.py \
  --dataset ../data/answer_generation_eval.json \
  --repetitions 3 \
  --output ../reports/answer-generation-reliability-v5-local.json
```

The GitHub Actions workflow also runs this live benchmark and uploads a JSON artifact. Compare prompt SHA-256, model digest, dataset SHA-256 and code commit before comparing repetitions. Read each answer and its evidence; literal matching and citation overlap do not establish semantic entailment. Complete the human adjudication worksheet before any release decision. Customer messaging remains disabled.


### M10M prompt v5 regression and live run

The generation prompt is now `support-answer-grounding-v5`. It requires concise but complete answers, including material units, scope, time windows, conditions, exceptions, ordered steps and caveats, and prohibits bare numbers or one-word answers when context is needed. Run the full backend suite with `cd backend && pytest -q`; the latest run passed 75 tests with 1 skipped on commit `260baa615ee665084ecbda804c55f16ad8222753` ([run 51404237376](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404237376)). The prompt-v5 live evaluation is [run 51404227304](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404227304); inspect its artifact and compare required-fact-group coverage and complete-answer pass rate against v4. The v4 baseline was 58.65% group coverage and 31.25% fully complete supported answers. Do not call v5 accepted until the new case-level report has been reviewed and human claim-to-evidence adjudication is complete.

## Latest answer-generation quality run (prompt v5)

Run [51404227304](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51404227304) completed successfully as a workflow on 2026-12-23. It evaluated 25 synthetic cases three times (75 observations) with local Ollama `llama3.2:3b`.

The quality gate **failed**:
- Answerability accuracy: 96%
- False-answer rate on unanswerable cases: 0%
- Escalation recall: 100%
- Citation precision/recall: 100%/100%
- Required fact-group coverage: 64.78%
- Fully complete supported-answer pass rate: 40%
- P50/P95 latency: 6.04s/8.03s

To inspect the raw output, open the Actions run, download artifact `answer-generation-evaluation-51404227304` (artifact ID `17692234398`), and inspect `answer-generation-reliability-51404227304.json`. The detailed checked-in report is [here](../reports/answer-generation-completeness-evaluation-2026-12-23.md).

Do not enable customer message delivery based on this run. A successful workflow only means the evaluation executed. Human adjudication and claim-to-evidence entailment review are still required.

## Ticket persistence and lifecycle verification

After starting the backend and obtaining a bearer token:

```bash
# Create a ticket
curl -X POST http://127.0.0.1:8000/api/v1/tickets \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"subject":"Cannot access my workspace","description":"The workspace returns an error after I sign in.","source":"manual"}'

# List tickets for the authenticated tenant
curl "http://127.0.0.1:8000/api/v1/tickets?limit=50&offset=0" \
  -H "Authorization: Bearer $ACCESS_TOKEN"

# Update a ticket status (use a real ticket ID)
curl -X PATCH "http://127.0.0.1:8000/api/v1/tickets/TKT-REPLACE/status" \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status":"validated","reason":"Account ownership checked."}'

# Inspect append-only application lifecycle events
curl "http://127.0.0.1:8000/api/v1/tickets/TKT-REPLACE/events" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

Invalid lifecycle transitions return HTTP 409. Ticket and event queries are tenant-scoped; PostgreSQL RLS is enabled for both tables. Event history is append-only through the application API, not cryptographically tamper-evident against database administrators.

## Frontend demo preview

Start the frontend from `frontend/` with `npm install` and `npm run dev`, then open http://localhost:3000/demo. The preview uses fictional ticket data, works without a login or backend, and does not call email, WhatsApp or any other provider. Approve/escalate actions only change the demo page's local state; no message is sent.

Latest frontend validation: production build passed in [run 51556876709](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556876709); browser tests passed 5/5 in [run 51556876663](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51556876663).

## Reproduce the 1,000-ticket API exercise

From the repository root:

```bash
python scripts/generate_dataset.py
python scripts/validate_ticket_dataset.py
python backend/scripts/benchmark_ticket_ingestion.py --dataset data/raw/tickets_1000.jsonl --output reports/ticket-ingestion-benchmark.json
```

The benchmark uses a temporary SQLite database, bootstraps two synthetic tenants, creates and lists 1,000 tickets, transitions 100 tickets, verifies event history and checks cross-tenant isolation. It never sends messages.

Latest successful run: [51557282393](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557282393). Full measured timings and limits are in [the report](../reports/ticket-ingestion-benchmark-2026-12-24.md). This sequential SQLite test is not a concurrent PostgreSQL or production capacity test.

## Redis throttling verification

Local unit tests use a fake Redis client and do not require a Redis service:

```bash
cd backend
pytest -q tests/test_rate_limit.py
```

The real Redis integration test is run by GitHub Actions with an ephemeral Redis 7 service: [run 51558919732](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558919732). To run it locally, start a disposable Redis instance and set `REDIS_RATE_LIMIT_TEST_URL=redis://localhost:6379/15` before running `pytest -q tests/test_rate_limit_redis_integration.py`.

Production must set `APP_ENV=production` and a private `REDIS_URL`. Missing or unavailable Redis blocks sensitive authentication/invitation requests with HTTP 503. No Redis endpoint is configured in this repository.


## Trusted reverse proxy configuration

By default, the rate limiter uses the direct TCP peer and ignores `X-Forwarded-For`. If deployed behind a controlled reverse proxy, set `TRUSTED_PROXY_CIDRS` to the exact proxy network ranges (comma-separated CIDRs). The resolver walks the forwarded chain from the trusted edge toward the first untrusted hop. Never trust all networks (for example `0.0.0.0/0`) and configure the proxy to overwrite or safely append the forwarding header. Unit tests cover untrusted spoofing, one and multiple trusted hops, malformed headers and invalid CIDR configuration.
