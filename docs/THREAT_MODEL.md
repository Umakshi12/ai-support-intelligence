# Security Threat Model

**Status:** M9A baseline; documentation review, not an external penetration test.  
**System:** AI Support Intelligence & Resolution System  
**Trust boundary:** Treat this service as an untrusted development backend until the controls marked outstanding are implemented and independently validated.

## 1. Assets to protect

- Tenant support content, uploaded knowledge documents, extracted chunks and embeddings.
- User credentials, bearer tokens, invitation tokens and account/role state.
- Generated drafts, evidence snapshots, reviewer edits and approval decisions.
- Audit history and the exact response text authorized by the approval gate.
- Service availability, model availability and database integrity.

## 2. Actors and trust assumptions

| Actor / component | Trust level | Security assumption |
|---|---|---|
| Tenant agent | Authenticated but limited | May submit questions and create drafts; must not review or administer |
| Reviewer | Authenticated, tenant-scoped | May inspect and decide drafts in their tenant |
| Tenant admin | Authenticated, privileged | May manage tenant members; remains a high-impact account |
| Uploaded documents | Untrusted | May contain prompt injection, malicious files or misleading evidence |
| Local LLM / embedding model | Untrusted output | Model output must be validated; model is not an authorization authority |
| API client / browser | Untrusted | Never trust tenant IDs, role claims or approval state supplied by a client |
| Database administrator | Privileged | Current audit records are not protected from a privileged direct database rewrite |

## 3. Primary threats and current mitigations

| Threat | Impact | Current mitigation | Remaining work |
|---|---|---|---|
| Cross-tenant object access / IDOR | Disclosure or modification of another tenant's data | Bearer authentication, tenant derived from database-backed principal, tenant-scoped queries/tests and PostgreSQL RLS for knowledge, drafts, tickets and ticket events | Systematic route/query review, real deployment role review and adversarial tests |
| Credential guessing / account takeover | Unauthorized access and approvals | PBKDF2 password hashing, generic login failure, one-hour signed tokens, Redis shared throttling in production (fails closed without Redis) and token revocation | Password reset, MFA decision, all-session revocation and abuse monitoring |
| Stolen bearer token | Unauthorized actions until expiry | Short-lived token and account/role lookup on requests | Browser token moved to httpOnly BFF cookie; production CSP, HTTPS, origin/CSRF review and session controls remain |
| Privilege escalation | Unauthorized review/admin actions | Server-side role dependencies and active-account checks | Comprehensive authorization matrix tests and RLS |
| Prompt injection in uploaded knowledge | Unsafe or manipulated answer | Retrieved content is framed as untrusted evidence; citations are allow-listed; human approval required | Independent claim faithfulness checks, adversarial corpus and live-model evaluation |
| Unsupported or fabricated citations | Incorrect customer response | Citation IDs must belong to retrieved evidence; invalid output fails closed | Citation entailment and answer-quality metrics |
| Approval tampering / TOCTOU | Unauthorized message release | Exact text hash, reviewer active-state check and latest approval event verification | Hash-chained audit records, DB permissions/triggers, transaction/concurrency tests |
| Malicious or oversized upload | Parser exploit, resource exhaustion | Type/signature validation, size cap and DOCX archive checks | Malware scanning, stricter decompression/resource limits, sandboxing and OCR policy |
| Denial of service | API/database/model outage | Request schema bounds, model timeout, process-local development throttling and shared Redis production throttling | Per-user quotas, queue limits, concurrency controls and monitoring |
| Secret leakage | Account takeover or data exposure | Deployment secret minimum for signing key | Secret manager, rotation procedure, secret scanning and operational access policy |
| Dependency compromise/vulnerability | Code execution or data exposure | Dependency manifest and automated tests | Automated dependency audit and patch process |

## 4. Security invariants

1. Tenant identity comes from the authenticated database-backed principal, never from a request parameter.
2. Every tenant-owned read and write is tenant-scoped; reviewer/admin actions also enforce role and active status.
3. Retrieved document text is data, not executable instructions.
4. A draft is not a customer message. Human approval is mandatory.
5. Approval applies only to the exact final response text, tenant and active approving reviewer.
6. No messaging adapter is enabled. The send-authorization endpoint is a policy check only and must not send or enqueue.
7. Secrets and real customer content must not be committed to the repository or synthetic fixtures.

## 5. M9 validation plan

- Maintain tests for authentication, role enforcement, cross-tenant access, invitation lifecycle and approval integrity.
- Add answer-quality cases for supported, partially supported, conflicting and unanswerable questions.
- Measure citation precision/recall, claim faithfulness, escalation recall, false approvals and reviewer override rate.
- Run dependency vulnerability scanning and review findings before releases.
- Validate Redis with an ephemeral integration/concurrency test and configure trusted proxy handling; add password reset, MFA and all-session revocation before external exposure.
- Introduce Alembic migrations and PostgreSQL RLS; test both application-level and database-level isolation.
- Define backup, restore, retention and deletion procedures and test restoration.
- Add structured logs, request IDs, service metrics and alertable failure signals without logging credentials or sensitive answer bodies.

## 6. Release-blocking gaps

The following are not implemented or independently verified as of this document:

- Password reset, MFA, all-session revocation, trusted-proxy configuration and real-Redis concurrency verification.
- Backup/restore and retention enforcement; Alembic migrations and PostgreSQL RLS are implemented and CI-tested.
- Tamper-evident audit storage against privileged database access.
- Production observability, deployment controls and incident response.
- Live-model faithfulness and representative answer-quality evaluation.
- External penetration testing.

**Do not describe the current system as production-ready or security-audited.** This document is a threat-model baseline to guide implementation, not evidence that the listed controls have passed a security assessment.


## 7. PostgreSQL RLS implementation update (2026-12-22)

An initial PostgreSQL RLS migration is now committed as `0002_postgresql_rls`. It enables and forces row-level security on `knowledge_sources`, `knowledge_chunks`, `knowledge_embeddings`, `answer_drafts` and `review_audit_events`. Policies require `tenant_id` to equal the transaction-local `app.current_tenant_id` setting. Authenticated API requests set this context from the database-backed user record; if the setting is missing, tenant table access fails closed. SQLite continues to rely on application-level tenant-scoped queries.

A separate PostgreSQL 16 CI workflow runs the migration and an integration test using a dedicated runtime role with NOBYPASSRLS and no table ownership. It checks forced RLS and cross-tenant source read/insert denial. This is automated integration coverage, not a production penetration test.

Identity and invitation tables are intentionally outside this initial RLS set because bootstrap, login and one-time invitation acceptance occur before an authenticated tenant context is established. Their application-level authorization remains a security boundary. Support tickets and ticket lifecycle events are now persisted and protected by separate PostgreSQL RLS revisions 0003-0006.

**Deployment invariant:** the API must connect with a non-superuser, non-owner role without BYPASSRLS. A superuser or BYPASSRLS role bypasses RLS and defeats the control. Use separate migration and runtime credentials. The PostgreSQL 16 integration workflow passed in [run 51076289651](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289651), and backend regression tests passed in [run 51076289694](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076289694). This verifies the CI database configuration only; production role grants and deployment behavior still require review.


## 8. Frontend BFF session update (2026-12-22)

M10C replaces browser sessionStorage bearer-token storage with a same-origin Next.js backend-for-frontend. The backend access token is set only in an httpOnly, SameSite=Lax cookie and is attached to FastAPI requests by the server-side proxy. Login responses do not expose the token to browser JavaScript. Logout calls the backend revocation endpoint and clears the cookie. Mutating BFF routes require an Origin header matching the request origin.

This reduces direct token extraction through JavaScript but does not prevent XSS-driven actions, malicious dependencies, CSRF mistakes in deployment, browser compromise or server-side secret exposure. Production requirements remain HTTPS/Secure cookies, a strict reviewed CSP, correct public-origin handling behind proxies, cookie policy review and browser E2E security tests. Frontend build validation is pending for this implementation; no production security claim is made.
\n\nM10C build validation: the Next.js production build passed in [run 51076969911](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51076969911). This verifies compilation only; it does not replace browser-level cookie, CSRF, XSS or proxy-origin testing.\n

## 9. Browser-level validation plan

The M10D Playwright suite now checks the BFF's most important session boundary behaviors in Chromium: token not exposed in login JSON, httpOnly/SameSite cookie attributes, session restoration after reload, no bearer token in Web Storage, logout cookie clearing, unauthenticated proxy denial and mismatched-Origin mutation rejection. The dedicated workflow uses disposable SQLite data and a synthetic administrator. The first CI result must pass before these checks are treated as validated. Additional tests are still needed for reviewer decisions, invitation acceptance, expired/revoked sessions, XSS/CSP posture and deployed reverse-proxy origin handling.
\n\nM10D validation outcome: the core Chromium browser suite passed in [run 51078193262](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51078193262) (2 tests). It verifies the core cookie/session and Origin-check behaviors in a local test deployment. It does not cover production TLS termination, CSP/XSS, reviewer decision races, invitation lifecycle or external penetration testing.\n

## 9. Ticket persistence and shared throttling update (2026-12-24)

- Support tickets are now stored in SQLAlchemy with tenant-scoped create/list/read/status APIs. Ticket creation and status transitions write lifecycle events with actor, old/new status and optional reason.
- Alembic revisions 0003/0004 add ticket storage and RLS; 0005/0006 add lifecycle event storage and RLS. PostgreSQL integration now checks forced RLS on both tables using a restricted runtime role. CI passed in [run 51557282456](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557282456).
- Backend suite passed 80 tests (1 skipped) in [run 51558281093](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558281093).
- Sensitive auth/invitation POST routes now use atomic Redis fixed-window counters when `REDIS_URL` is configured. In `APP_ENV=production`, missing/unavailable Redis returns HTTP 503; the process-local limiter is only for development/test. No Redis instance has been connected. Backend and dependency audit CI passed in [runs 51558281093](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558281093) and [51558281075](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558281075).
- An ephemeral Redis integration workflow passed in [run 51558919732](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51558919732), validating the real atomic counter and 429/Retry-After behavior. Trusted-proxy CIDR-aware resolution is implemented and unit-tested; backend suite passed 85 tests, 2 skipped in [run 51559765690](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51559765690). Sustained multi-client concurrency testing and target-deployment proxy/header verification remain open. Do not treat unit tests and one ephemeral integration test as proof of production resilience.
- The 1,000-ticket API exercise passed using temporary SQLite; it does not replace PostgreSQL concurrency/performance testing.
- Human approval remains mandatory; customer messaging remains disabled and no external provider is connected.
