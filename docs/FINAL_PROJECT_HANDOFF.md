# Final Project Handoff and Owner Action Plan

**Date:** 2026-12-25  
**Repository:** https://github.com/Umakshi12/ai-support-intelligence  
**Application version:** 0.9.0  
**Release decision:** NOT READY for a customer-facing pilot or production  
**Operating policy:** Human approval is mandatory. Customer messaging and autonomous sending remain disabled.

This is the handoff document for the current engineering MVP. It separates implemented engineering from work requiring code, real infrastructure, independent validation, or owner approval. A green unit-test run does not make the product production-ready.

## 1. Executive status

The engineering MVP has a FastAPI backend and Next.js reviewer/admin workspace. It supports tenant-scoped knowledge and ticket workflows, retrieval, evidence-grounded draft generation, human review, account administration, and audit history.

The project has automated synthetic evaluation and security/operations foundations. Synthetic tests do not establish factual correctness on real support cases, and CI does not provision or operate production infrastructure.

**Current disposition:** suitable for continued engineering and controlled internal testing with synthetic data; not approved for real customer data or customer-facing use until the release blockers are closed.

## 2. What is implemented

### Product and workflow
- FastAPI backend and Next.js reviewer/admin workspace.
- Tenant-scoped user administration, invitations, roles and account status.
- Ticket create/list/detail, lifecycle transitions, priority, assignment and event history.
- PDF, DOCX and UTF-8 TXT knowledge ingestion and tenant-scoped source lifecycle.
- Semantic, BM25 and hybrid retrieval.
- Local Ollama answer-generation adapter and evidence/citation allow-list validation.
- Persistent drafts and evidence snapshots; reviewer edit, approve, reject and escalation workflow.
- Exact-content server-side approval authorization. Approval is a workflow decision; it does not send a message.
- Human approval remains mandatory and send capability remains disabled.

### Authentication and security
- Password hashing and signed access tokens.
- Individual logout and account-wide logout.
- Password change with current-password verification.
- Session invalidation after password, role or account-status changes.
- Same-origin Next.js BFF and httpOnly cookie session.
- Shared Redis-backed authentication throttling and trusted-proxy CIDR handling.
- Production startup guards for strong authentication secret, shared Redis and disabled automatic schema creation.
- PostgreSQL RLS integration tests.
- Separate migration-owner and restricted runtime DB roles in the local Compose stack; runtime role is denied UPDATE/DELETE/TRUNCATE on review audit events.
- Per-draft SHA-256 review audit hash chain, migration backfill and authenticated chain-verification endpoint. A signed external chain-head anchor utility and focused unit-test workflow have been added; focused utility unit-test CI passed in [run 51810683623](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51810683623); independent-storage deployment validation is pending. See [audit anchoring guide](AUDIT_ANCHORING.md).

### Testing and operations foundation
- 1,000-ticket synthetic corpus with structural QA.
- Sequential SQLite ticket API exercise; this is not a concurrent PostgreSQL capacity test.
- Backend, PostgreSQL migration/RLS, browser BFF and dependency-audit CI workflows have passed on previously verified commits. Check the Actions tab for the exact head SHA before treating a result as current.
- Health and database-aware readiness endpoints, request correlation ID, structured request logs and opt-in Prometheus request counters/latency histogram (`/metrics` disabled by default). backend endpoint tests passed in [run 51810751598](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51810751598). External scraping, dashboards, alerting, tracing and incident response remain open; see [observability guide](OBSERVABILITY.md).
- Docker Compose foundation for Next.js, FastAPI, PostgreSQL and Redis.
- PostgreSQL logical backup and restore scripts with checksum and destructive-restore safeguards.
- Backup/restore shell-safety CI passed in [run 51751750997](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51751750997). The real PostgreSQL 16 backup/restore round-trip and restored-row verification passed in [run 51804781997](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51804781997).

## 3. AI quality status

The v1.6 automated synthetic benchmark ran 25 cases × 3 repetitions per model (75 observations/model). Both Llama 3.2 3B and Qwen 2.5 3B reported:
- 100% answerability accuracy;
- zero false answers and zero false abstentions on this fixture;
- 100% required fact-group completion;
- 100% citation precision/recall by the benchmark's citation-ID metric;
- 100% final forbidden-content and prompt-injection checks.

Llama P95 latency was 9.27 seconds; Qwen P95 latency was 13.07 seconds. Llama was faster; Qwen had higher exact answer consistency in the recorded runs.

These are synthetic automated checks, not a factuality guarantee. Citation-ID overlap is not semantic entailment. Human claim-to-source review and an independently authored representative dataset remain necessary. Neither model is approved for autonomous customer replies.

References:
- [Model comparison report](../reports/answer-generation-model-comparison-2026-12-24.md)
- [Human adjudication worksheet](../reports/ANSWER_ADJUDICATION_TEMPLATE.md)
- Llama evaluation [run 51596426872](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426872)
- Qwen evaluation [run 51596426874](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51596426874)

## 4. Remaining work and release gates

### A. Engineering work still to implement

| Priority | Work | Completion evidence |
|---|---|---|
| P0 | Email-based password recovery with expiring single-use tokens, rate limits and audit events | Backend tests, browser E2E and sandbox email test |
| P0 | MFA enrollment, challenge, recovery codes and lost-device policy | Backend/browser tests, secure secret storage and recovery procedure |
| P0 | Independent audit-chain anchoring and tail-truncation detection | Signed export/verification utility and manifest-tamper unit tests added; CI result pending. Still require an independent signer/storage boundary, read-only DB access, scheduled exports and a PostgreSQL tail-deletion drill |
| P0 | Production observability | Opt-in Prometheus endpoint and local request logs are implemented; still require private scrape ingress, external metrics/error/uptime monitoring, alert rules, dashboards and incident runbooks |
| P0 | Concurrent PostgreSQL load and multi-worker Redis testing | Reproducible workload and documented throughput/latency/error limits |
| P1 | Deployment automation and rollback | CI/CD to selected host, migration job, health checks and rollback procedure |
| P1 | Production web security configuration | HTTPS, Secure cookies, CSP, CSRF/origin, host validation, proxy and secrets review |
| P1 | Scheduled encrypted off-host backup and retention | Automated schedule, separate failure domain and retention/deletion policy |
| P1 | Real isolated restore drill | Restore to separate PostgreSQL target, run migrations and app/tenant/audit smoke tests, record RPO/RTO |
| P1 | Accessibility and manual product review | Keyboard/screen-reader checks, responsive review and documented fixes |

OCR for image-only PDFs and pgvector/ANN are deferred enhancements, not launch blockers unless the selected workload requires them.

### B. Human and owner validation

| Owner | Action | Required evidence |
|---|---|---|
| Project owner | Review all 25 cases for each model using the adjudication worksheet | Claim supported/unsupported/partial, citation correctness, omissions, unsafe answer and notes |
| Project owner | Approve answer-quality thresholds and model selection | Written decision; CI is not owner approval |
| Project owner/domain reviewer | Supply independently authored, permission-cleared support cases | Provenance, expected answerability, policy labels and evidence references |
| Project owner | Decide MFA and account recovery policy | Approved TOTP/passkey and recovery-code policy |
| Project owner | Select hosting/cloud and region | Provider, project/account and environment ownership |
| Project owner | Supply secrets through the hosting secret manager | Auth, DB, Redis and bootstrap secrets; never commit them |
| Project owner | Select email provider and authorize credentials | Verified sender/domain, SPF/DKIM/DMARC and provider credentials |
| Project owner | Select domain/DNS and approve public exposure | Domain ownership and TLS termination plan |
| Project owner | Approve backup storage and retention | Encrypted object storage, access policy, retention and recovery contact |
| Project owner | Approve pilot scope | Tenant, named reviewers, data-processing permission, rollback contact and explicit go/no-go |

Do not upload real customer tickets until privacy, retention, access-control, contractual and data-processing requirements have been reviewed.

### C. Final release acceptance

- [ ] Human adjudication completed and quality thresholds accepted.
- [ ] Independent semantic entailment evaluation completed.
- [ ] Password recovery and MFA implemented and tested, or a documented owner-approved alternative exists.
- [ ] Production database privileges, RLS, secrets and network boundaries reviewed.
- [ ] Audit chain has independent anchoring and tamper/tail-deletion tests.
- [ ] PostgreSQL concurrency/load tests meet agreed limits.
- [ ] Scheduled off-host backups and isolated restore drill pass.
- [ ] Monitoring, alerting, incident and rollback runbooks are operational.
- [ ] HTTPS, cookie, CSP, CSRF, proxy and accessibility reviews pass.
- [ ] Deployment and migration/rollback validated in staging.
- [ ] Owner explicitly authorizes the limited customer pilot.

## 5. Backup/restore CI: verified

The operator scripts and mocked safety tests passed in [run 51751750997](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51751750997).

A real PostgreSQL round-trip was added in [run 51751866313](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51751866313). Backup succeeded, but restore failed because the CI runner's PostgreSQL client was newer than the PostgreSQL 16 service and emitted a configuration command unsupported by that server (transaction_timeout). This is a client/server major-version mismatch in the test setup, not evidence of corrupt backup data.

The workflow was changed to run the PostgreSQL client inside a PostgreSQL 16 job container and connect to the service by its hostname (not localhost). **The corrected workflow is queued in [run 51804781997](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51804781997) and still requires a successful result.** Do not mark the real restore drill complete until the round-trip and restored-row verification both pass.

Even a passing CI round-trip only validates the script against a disposable database. Production still needs encrypted off-host storage, scheduling, retention and an isolated restore drill against the actual deployment version.

## 6. What the project owner needs to do

### Before staging deployment
1. Choose the cloud/hosting provider and deployment region.
2. Confirm domain and DNS ownership.
3. Choose managed PostgreSQL and Redis services.
4. Choose an email provider for password recovery and security notifications.
5. Decide who will be the initial tenant administrator and support-answer reviewers.
6. Provide credentials only through the selected provider's secret manager or authorized connection flow.

### Before a customer pilot
1. Complete the 25-case-per-model human adjudication worksheet.
2. Provide or approve an independent support evaluation dataset and acceptance thresholds.
3. Approve the account recovery/MFA policy.
4. Approve data retention, privacy and backup policies.
5. Complete staging security, load, restore and accessibility reviews.
6. Explicitly authorize the pilot scope and named reviewers.

### Not required from you right now
- You do not need to connect WhatsApp, SMS or customer messaging.
- You do not need to enable autonomous sending.
- You do not need to approve production deployment before staging evidence exists.
- You do not need to manually run backend CI; GitHub Actions provides that evidence.

## 7. Safe local run instructions

See [CONTAINER_DEPLOYMENT.md](CONTAINER_DEPLOYMENT.md). The local Compose stack is a development/staging foundation, not a public production deployment.

For backup and restore operator instructions, see [BACKUP_RESTORE.md](BACKUP_RESTORE.md). Restore is destructive and must only target a deliberately provisioned recovery database after checksum verification.

For local test commands, see [TESTING_GUIDE.md](TESTING_GUIDE.md).

## 8. Canonical project documents

- [README](../README.md) - overview and quick start.
- [Milestone tracker](MILESTONE_TRACKER.md) - implementation checklist and milestone history.
- [Release readiness](RELEASE_READINESS.md) - formal release blockers and acceptance gate.
- [Engineering master document](ENGINEERING_MASTER_DOCUMENT.md) - technical implementation history.
- [Threat model](THREAT_MODEL.md) - assets, trust boundaries and threats.
- [Container deployment](CONTAINER_DEPLOYMENT.md) - local Compose setup.
- [Backup and restore](BACKUP_RESTORE.md) - operator backup/restore procedure.\n- [Audit anchoring](AUDIT_ANCHORING.md) - signed external chain-head manifests, verification and operational release gates.\n- [Observability](OBSERVABILITY.md) - health/readiness, request logs, metrics and monitoring release gates.
- [Model comparison](../reports/answer-generation-model-comparison-2026-12-24.md) - v1.6 synthetic evaluation.
- [Adjudication worksheet](../reports/ANSWER_ADJUDICATION_TEMPLATE.md) - human model-answer review.

## 9. Final statement

The engineering MVP is implemented; production readiness is not. The highest-risk remaining items are factual claim verification, account recovery/MFA, independent audit anchoring, real deployment controls, backup recovery evidence and operational monitoring. Keep the system in reviewer-only mode until the release gates are met and the project owner gives explicit approval.

## MFA status update (2026-12-25)
The repository now contains tested TOTP/AES-GCM/recovery-code cryptographic primitives and an implementation checklist in [MFA_IMPLEMENTATION.md](MFA_IMPLEMENTATION.md). This is not an end-to-end MFA feature: login remains password-only and MFA must not be described as enabled. Enrollment persistence, login challenge enforcement, replay prevention, consume-once recovery codes, rate limits, BFF/UI, migration/RLS and full CI verification remain outstanding.


## MFA update (2026-12-25)
TOTP MFA is now integrated into backend authentication and the Next.js reviewer workspace. The login flow returns a restricted five-minute challenge for MFA-enabled accounts and does not issue a full access token until verification. Recovery codes are hashed and consumed once; TOTP replay and challenge replay are rejected. See docs/MFA_IMPLEMENTATION.md. Alembic revision 0010_user_mfa is committed. Same-commit CI and staging PostgreSQL/browser verification remain pending; production enablement requires a separately managed MFA_ENCRYPTION_KEY.


## Password recovery update (2026-12-25)
Password recovery is implemented with non-enumerating requests, hashed one-time 20-minute tokens, session revocation and forgot/reset UI. SMTP is opt-in, STARTTLS-only and disabled by default. No email has been sent. See docs/PASSWORD_RECOVERY.md. Alembic revision 0011_password_reset is committed; CI and staging checks remain pending.


## Staging provider selection and preparation update (2026-12-25)

The owner selected Render, Gmail and Cloudflare R2. The repository now contains [the Render datastore Blueprint](../render.yaml), [the separate app-services Blueprint](../render-services.yaml), [provider setup and security guide](RENDER_GMAIL_R2_STAGING.md), and an age-encrypted R2 backup uploader/container under `scripts/backup/`. This is configuration preparation only: nothing has been provisioned, no secrets have been entered, Gmail delivery is disabled, and no scheduled backup is active.

**Critical deployment gate:** the Render Blueprint intentionally separates the migration-owner connection from the API runtime `DATABASE_URL`. The latter must be populated with a least-privilege, non-superuser, non-BYPASSRLS role before deployment. Never point the API at the Render database-owner connection. Complete staging PostgreSQL RLS verification before any real customer data is used.

Next owner actions are documented in [RENDER_GMAIL_R2_STAGING.md](RENDER_GMAIL_R2_STAGING.md). Do not schedule R2 backups until a manual encrypted upload, download, offline decryption and isolated restore drill passes. Gmail is for password-reset links only; ticket-response delivery and autonomous sending remain disabled. Review Render resource plans and charges before approving a Blueprint.


## 8. Render staging configuration review (2026-12-25)

The Render setup is prepared but **not deployed**. A pre-provisioning review fixed two issues: the Redis Key Value resource now explicitly sets `ipAllowList: []` for private-network-only access, and the frontend image no longer sets a build-time `BACKEND_API_URL=http://api:8000` that would override the Render private service host/port supplied as `BACKEND_API_HOSTPORT`. Render's current Blueprint specification documents both the Key Value access-list requirement and `hostport` service references. See [Render + Gmail + R2 setup](RENDER_GMAIL_R2_STAGING.md).

Still required: owner approval of Render plans/charges; provisioning PostgreSQL/Redis; operator-run restricted DB role setup and Alembic migrations; app deployment and live reviewer smoke tests; secret entry in Render; and a real encrypted R2 upload plus isolated restore drill. Gmail password-reset delivery remains disabled until credentials are configured and a controlled test is authorized. Human approval remains mandatory; no customer messaging is enabled.


## 9. Encrypted R2 backup uploader hardening (2026-12-25)

The R2 uploader now verifies the uploaded encrypted archive and its SHA-256 sidecar with S3 `head-object` before deleting local plaintext dump/checksum/manifest artifacts from the ephemeral job workspace. A mocked integration test checks that only encrypted archive/checksum/manifest objects are uploaded and that local plaintext staging files are removed after successful remote verification. The test runs in the Render configuration workflow, which also builds the backup container. This is still not a live Cloudflare R2 integration or recovery drill: bucket-scoped credentials, a real upload/download, offline age decryption and isolated PostgreSQL restore remain pending.
