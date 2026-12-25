# Release readiness checklist

**Repository:** https://github.com/Umakshi12/ai-support-intelligence  
**Application version:** 0.9.0  
**Decision:** NOT READY for a customer-facing pilot or production deployment.  
**Policy:** Human approval remains mandatory. Customer messaging is disabled. No external integrations are connected.

This document separates completed engineering from the work that still requires validation, real infrastructure, customer data, or an explicit owner decision. The consolidated owner checklist is in [FINAL_PROJECT_HANDOFF.md](FINAL_PROJECT_HANDOFF.md). The canonical milestone history remains in [MILESTONE_TRACKER.md](MILESTONE_TRACKER.md).

## Verified engineering baseline

- FastAPI backend and Next.js reviewer/admin workspace, including authenticated ticket intake, triage, evidence review, draft editing, approval/rejection and audit history.
- Tenant-scoped persistence, PostgreSQL row-level security integration, Redis-backed auth throttling, same-origin BFF/httpOnly sessions and server-side exact-content approval authorization.
- Document ingestion for PDF, DOCX and UTF-8 TXT; semantic, BM25 and hybrid retrieval; Ollama local generation; citation allow-listing; fail-closed safety and completeness gates.
- Synthetic 1,000-ticket corpus, stratified splits and structural QA; sequential SQLite API exercise covering 1,000 creates/reads and 100 status transitions. These are not concurrent PostgreSQL or AI-resolution benchmarks.
- Latest backend suite passed in [run 51746095613](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095613).
- PostgreSQL RLS integration and migration verification passed [run 51746095687](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095687).
- Dependency audit passed [run 51746095527](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095527).
- Browser BFF E2E passed in [run 51746095596](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095596).
- Application operations baseline: `/health` liveness and database-aware `/ready` readiness probes, validated request correlation IDs (`X-Request-ID`) and structured request logs. Backend [51748637366](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748637366), PostgreSQL RLS [51748637337](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748637337), browser BFF E2E [51748637315](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748637315) and dependency audit [51748637328](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748637328) passed on commit `8257cc6`. This is a foundation only; external metrics, traces, alerts and runbooks remain open.

## Release blockers

### 1. Answer quality and factual faithfulness

- [x] Complete the v1.6 safety-v5 and completeness-v1.5 automated evaluation on the frozen 25-case synthetic set (three repetitions/model, 75 observations/model). Llama [51596426872](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426872), Qwen [51596426874](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426874). Both achieved 100% answerability accuracy, 0% false answers, 0% false abstentions, 100% escalation precision/recall, 100% complete fact-group pass, 100% citation precision/recall, 100% final forbidden-content check and 100% prompt-injection check. Llama P95 latency 9.27s; Qwen 13.07s. Llama exact answer consistency 96%; Qwen 100%. See [v1.6 comparison report](../reports/answer-generation-model-comparison-2026-12-24.md).
- [x] Implement evidence-only completeness repair with verbatim relevant sentences, citations and extractive fallback for empty/non-text model outputs; it fails closed when cited evidence is unavailable, malformed or too long.
- [x] Add required qualifier coverage for webhook retry stop conditions, invoice missing-field exceptions, upload formats/maximum size and email-verification timing.
- [x] Safety gate v4 blocks unsupported trial-extension and refund-guarantee denials. Safety gate v5 also normalizes model-authored insufficient responses to generic abstentions and clears citations and escalation text that could retain unsupported claims.
- [x] Add regression coverage for unsupported refund guarantees, trial-extension denials, structured/empty answers, insufficient-answer normalization and evidence-only repair. The latest backend suite passed in [run 51746095613](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095613).
- [ ] Human-adjudicate every material claim against the exact cited evidence using [ANSWER_ADJUDICATION_TEMPLATE.md](ANSWER_ADJUDICATION_TEMPLATE.md). The synthetic metrics do not prove semantic correctness.
- [ ] Add independent semantic entailment scoring and false-approval measurement; lexical fact-group coverage and citation-ID overlap are not entailment.
- [ ] Expand beyond the 25-case synthetic set with independently authored, representative and permission-cleared support cases, including multilingual, long-document, conflicting-source and adversarial examples.
- [ ] Define answer-quality acceptance thresholds after human adjudication. Keep customer-facing use disabled until the thresholds and release controls pass.
- [ ] Historical v1.2 baseline (superseded by v1.6): Llama 68% answerability / 0% false answers / 50% false abstentions / 72% citation precision-recall; Qwen 80% / 11.11% / 25% / 68%. This baseline motivated the subsequent repair and safety iterations.


### 2. Security and audit integrity

- [x] Implement account-wide session revocation using a per-user `auth_version` claim and authenticated `POST /api/v1/auth/logout-all`; individual token revocation remains available. Migration `0008_user_auth_version.py` supports fresh metadata-created schemas and upgrades from earlier schemas.
- [x] Implement authenticated password change with current-password verification, password-reuse rejection and all-session invalidation. Role changes and account disable/enable transitions also invalidate old sessions. The responsive `/settings` page uses a same-origin BFF route and clears the revoked browser cookie on success.
- [ ] Implement email-based password reset and MFA enrollment/recovery. Backend tests, PostgreSQL RLS, frontend production build, browser BFF E2E and dependency audit passed on [commit 2e7fde6](https://github.com/Umakshi12/ai-support-intelligence/commit/2e7fde6b6a0dcdaf780f1cdac16432f67414f11d).
- [x] Add per-draft SHA-256 hash chaining, migration 0009 backfill and an authenticated `/api/v1/reviews/drafts/{id}/events/verify` endpoint; a regression test modifies a stored event and verifies detection. Backend and PostgreSQL migration/RLS CI passed in [runs 51746095613](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095613) and [51746095687](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51746095687).\n- [~] Add signed external chain-head anchor export and live-database verification utility with manifest tamper tests. The utility and focused unit-test workflow passed in [run 51810683623](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51810683623). Independent signer key, least-privilege cross-tenant read access, immutable off-host storage, schedule/alerts and PostgreSQL tail-deletion drill remain open. See [audit anchoring guide](AUDIT_ANCHORING.md).
- [ ] Restrict production database write privileges and preserve independent backups or external hash anchors. The hash chain detects event edits and broken interior links, but cannot detect deletion of the final event without an independently preserved chain-head anchor. It is also not immutable against a database superuser who can rewrite the full chain.
- [~] Verify shared Redis throttling under concurrent client load: 20 simultaneous login attempts produced exactly 10 allowed attempts and 10 rate-limited responses under the 10-request policy in [run 51748920349](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920349). Multi-worker/multi-replica load and soak testing remain open.
- [x] Fail fast at production startup when `AUTH_SECRET_KEY` is shorter than 32 characters, `REDIS_URL` is absent, or `AUTO_CREATE_SCHEMA` is enabled; covered by backend [51749656344](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656344), PostgreSQL RLS [51749656353](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656353), browser E2E [51749656360](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656360), dependency audit [51749656346](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656346) and container build [51749656356](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749656356) on commit `6df4f9287b1b86dd39769e7d64c15d5118dda18b`.
- [ ] Validate trusted proxy CIDRs, forwarded-header behavior, HTTPS, cookie domain/path, CSRF protections, CSP and allowed origins in the actual target deployment.
- [ ] Review deployed PostgreSQL runtime role grants and RLS policies, including cross-tenant read/write attempts for every tenant-owned table.
- [ ] Rehearse Alembic upgrades and rollback against a backed-up copy of the intended production database.

### 3. Operations and production readiness

- [~] Add guarded PostgreSQL logical backup and restore scripts with archive preflight, SHA-256 sidecar verification, restrictive local permissions and an explicit destructive-restore confirmation. Shell syntax and mocked backup/restore safety tests passed in [run 51751750997](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51751750997); see [backup/restore guide](BACKUP_RESTORE.md). This is tooling only: encrypted off-host storage, scheduling, retention and an isolated production-like restore drill are still release blockers.

- [x] Add a local Docker Compose stack for the Next.js frontend, FastAPI API, PostgreSQL and Redis, with migrations, health checks and internal-only database/cache/API networking. Compose validation and both image builds passed in [run 51749347451](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51749347451).
- [ ] Choose and provision staging/production hosting, PostgreSQL, Redis, domains and TLS. No production infrastructure is currently connected.
- [ ] Add CI/CD deployment, environment/secrets management, health checks and staging smoke tests.
- [ ] Implement automated backups, restore drills, retention and deletion policies.
- [x] Add structured request logs, validated request IDs, liveness/readiness probes and opt-in Prometheus request counters/latency histogram (`/metrics` disabled by default); see [observability guide](OBSERVABILITY.md). backend, PostgreSQL RLS, browser E2E and dependency CI passed on commit `8257cc6`.\n- [x] Separate local Compose migration-owner credentials from the API's non-superuser runtime role; the runtime role is verified to have no SUPERUSER/BYPASSRLS and no UPDATE/DELETE/TRUNCATE on `review_audit_events`. Full container startup smoke passed [run 51750632624](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51750632624); PostgreSQL RLS and append-only privilege tests passed [run 51750632601](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51750632601). Production secret provisioning and target-host role/grant review remain required.
- [~] Add external metrics, distributed traces, alerting and incident runbooks. A Prometheus-compatible metrics endpoint is implemented and opt-in; backend endpoint tests passed in [run 51810751598](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51810751598); managed scraping, dashboards, alert delivery, distributed traces, external error reporting and incident runbooks remain open. See [observability guide](OBSERVABILITY.md). Latest backend [51748920362](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920362), PostgreSQL [51748920354](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920354), browser E2E [51748920345](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920345), dependency audit [51748920360](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920360), and Redis concurrency [51748920349](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51748920349) workflows passed on code commit `e96cf408ddb16027a782dbc823f81d6c0e6a25c8`.
- [ ] Run concurrent PostgreSQL load tests with representative request mix; the existing SQLite benchmark is sequential and must not be used as a production capacity claim.
- [ ] Complete accessibility, keyboard navigation, responsive layout and manual reviewer/admin UX review.
- [ ] Review dependency audit findings and complete a documented threat-model review.

### 4. Messaging and external integrations (intentionally disabled)

- [ ] Do not connect email, WhatsApp, SMS or other customer channels until approval controls and answer quality are accepted.
- [ ] Before any channel is enabled, implement idempotency keys, bounded retries, delivery receipts, dead-letter handling and a message-send audit trail.
- [ ] Implement secure invitation email delivery and tokenized invitation URL flow.
- [ ] Require explicit owner approval before connecting credentials or enabling delivery. Until then, the product must remain draft/review-only.

### 5. Deferred scale and ingestion capabilities

- [ ] OCR and image-only PDF extraction.
- [ ] pgvector/ANN retrieval only after measured corpus size and latency justify the added operational dependency.
- [ ] Independent relevance-label review and a larger real-world knowledge retrieval benchmark.

## Exit criteria

A customer-facing pilot may be considered only when all of the following are true:

1. The v1.6 automated synthetic evaluations pass the recorded answerability, false-answer, false-abstention, completeness, citation, escalation and final safety checks on 25 cases × 3 repetitions/model. This is not semantic-entailment acceptance; human-adjudicated evidence and broader independently authored cases remain required.
2. Human adjudication confirms claim-to-citation support and no unresolved critical safety failures remain.
3. Security controls, audit integrity, database roles, session recovery and deployment hardening are verified in staging.
4. Backups are restored successfully in a rehearsal; monitoring and incident response are operational.
5. A representative concurrent PostgreSQL benchmark and accessibility/manual product review pass.
6. The owner explicitly approves the pilot and any messaging integration. Human approval remains in force unless separately and explicitly changed through a reviewed policy decision.

**Current release disposition: blocked.** The application is a tested engineering MVP, not a production-ready autonomous support system.

## MFA release gate (added 2026-12-25)
- [x] Cryptographic primitives and isolated tests committed; see [MFA implementation notes](MFA_IMPLEMENTATION.md).
- [ ] MFA enrollment persistence and confirmation flow.
- [ ] Password login must return a restricted MFA challenge, never a normal access token, for MFA-enabled users.
- [ ] TOTP replay prevention and atomic single-use recovery-code consumption.
- [ ] Redis throttling, account recovery/disable controls, session invalidation and frontend BFF/E2E.
- [ ] PostgreSQL migration/RLS tests and key backup/restore drill.
- **Release status:** MFA is not active. Do not market or enforce it until every item above passes.


## MFA release gate (updated 2026-12-25)
- [x] Backend TOTP enrollment, challenge-only login, replay prevention, single-use recovery codes and session revocation implemented.
- [x] Next.js BFF and account-security UI integration implemented.
- [x] Alembic revision 0010_user_mfa and backend integration tests committed.
- [ ] Same-commit backend, frontend, browser E2E, security audit, container and PostgreSQL/RLS workflows pass.
- [ ] Add complete browser E2E for enrollment, MFA login, recovery code, disable and session expiry.
- [ ] Apply migration in staging, verify RLS behavior and rehearse rollback/recovery.
- [ ] Provision MFA_ENCRYPTION_KEY in secret manager and independently back it up.
- **Release status:** implementation committed, verification and staging gates remain open. Do not declare production-ready yet.


## Password recovery release gate (updated 2026-12-25)
- [x] Non-enumerating reset request, hashed one-time token, 20-minute expiry and session revocation implemented.
- [x] SMTP adapter requires STARTTLS and is disabled by default; public BFF never returns development reset tokens.
- [x] Forgot/reset frontend routes and backend lifecycle tests committed.
- [ ] Same-commit backend/frontend/browser/PostgreSQL/container/security CI passes.
- [ ] Configure sender domain (SPF/DKIM/DMARC), SMTP secret and FRONTEND_BASE_URL in deployment secret manager after approval.
- [ ] Staging email delivery and reset-flow exercise.
- **Release status:** code implemented; CI and staging/email delivery remain open. No outbound email has been sent.


## Staging provider selection (2026-12-25)

- [x] Owner selected Render hosting, Gmail SMTP and Cloudflare R2 backup storage.
- [x] Add Render Blueprint for API, reviewer frontend, managed PostgreSQL 16 and Redis; migration command uses a separate migration URL and runtime URL remains a manual restricted-role secret.
- [x] Document Gmail STARTTLS configuration for password recovery only; email remains disabled by default.
- [x] Add age-encrypted PostgreSQL backup uploader and isolated backup container for R2; credentials are runtime-only.
- [ ] Validate Render Blueprint in the Render dashboard and review recurring charges before provisioning.
- [ ] Create restricted PostgreSQL runtime and backup roles; verify neither can bypass RLS and do not use the migration-owner URL for API traffic.
- [ ] Add secrets in Render's environment manager, not GitHub or chat.
- [ ] Complete manual R2 upload/download/decrypt/restore drill before enabling any scheduled backup.
- [ ] Verify Gmail sender and send only a controlled password-reset test to an owner-controlled mailbox; keep ticket-response sending disabled.

See [RENDER_GMAIL_R2_STAGING.md](RENDER_GMAIL_R2_STAGING.md). Provider selection and checked-in templates do not mean staging is deployed or production-ready.


### 6. Render/Gmail/R2 deployment preparation

- [x] Prepare separate datastore-only and application-service Blueprints, a restricted runtime database-role helper, and encrypted R2 backup container/uploader.
- [x] Correct the Redis Blueprint to use `ipAllowList: []` for private-only access.
- [x] Correct the frontend container so it honors Render's `BACKEND_API_HOSTPORT` instead of a baked-in local Docker hostname.
- [x] Render configuration workflow passed on the prior deployment-config commit; backend tests, PostgreSQL RLS and dependency audit passed on commit `15340c2`. Recheck the latest Actions runs after the follow-up fixes before deployment.
- [ ] Render resources provisioned and priced/approved by owner.
- [ ] Restricted DB role created, migrations applied, API and frontend deployed, `/ready` healthy, and reviewer login/ticket/review flows smoke-tested.
- [ ] Gmail sender credentials verified in Render secret settings; password-reset email remains disabled until a controlled test is authorized.
- [ ] Encrypted R2 backup uploaded, checksum verified, age decryption verified offline, and PostgreSQL restored to an isolated target with application/tenant/audit smoke tests.


### Encrypted R2 backup uploader hardening

- [x] Add `scripts/test_r2_backup.sh` mocked integration coverage: ensure plaintext dumps are never uploaded, encrypted archive/checksum/manifest uploads are issued, remote archive and checksum `head-object` checks run, and local plaintext staging artifacts are removed only after verification.
- [x] Run this test in the Render staging configuration workflow and build the backup container in CI.
- [ ] Complete a real Cloudflare R2 upload/download, verify checksum, decrypt with the offline age identity and restore to isolated PostgreSQL 16; provider credentials and a recovery target are still required.
