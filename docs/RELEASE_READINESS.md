# Release readiness checklist

**Repository:** https://github.com/Umakshi12/ai-support-intelligence  
**Application version:** 0.9.0  
**Decision:** NOT READY for a customer-facing pilot or production deployment.  
**Policy:** Human approval remains mandatory. Customer messaging is disabled. No external integrations are connected.

This document separates completed engineering from the work that still requires validation, real infrastructure, customer data, or an explicit owner decision. The canonical milestone history remains in [MILESTONE_TRACKER.md](MILESTONE_TRACKER.md).

## Verified engineering baseline

- FastAPI backend and Next.js reviewer/admin workspace, including authenticated ticket intake, triage, evidence review, draft editing, approval/rejection and audit history.
- Tenant-scoped persistence, PostgreSQL row-level security integration, Redis-backed auth throttling, same-origin BFF/httpOnly sessions and server-side exact-content approval authorization.
- Document ingestion for PDF, DOCX and UTF-8 TXT; semantic, BM25 and hybrid retrieval; Ollama local generation; citation allow-listing; fail-closed safety and completeness gates.
- Synthetic 1,000-ticket corpus, stratified splits and structural QA; sequential SQLite API exercise covering 1,000 creates/reads and 100 status transitions. These are not concurrent PostgreSQL or AI-resolution benchmarks.
- Latest backend suite: 105 passed, 2 skipped in [run 51569890883](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890883).
- PostgreSQL RLS integration passed [run 51569890826](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890826).
- Dependency audit passed [run 51569890924](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890924).
- Browser BFF E2E passed 7/7 in [run 51569890951](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890951).

## Release blockers

### 1. Answer quality and factual faithfulness

- [~] Preliminary v1.2 results are archived: Llama [51568799603](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568799603) had 72% accuracy, 0% false answers and 43.75% false abstentions; Qwen [51568799432](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51568799432) had 84% accuracy, 0% false answers and 25% false abstentions. Qwen is the leading candidate, but neither is accepted. Final reruns including the subscription-renewing intent fix are running: [Llama 51569890968](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890968) and [Qwen 51569890991](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51569890991).
- [ ] Reduce false abstentions without allowing unsupported claims. The preliminary v1.2 runs both had 0% false answers, but false abstentions remain high: 43.75% for Llama and 25% for Qwen.
- [ ] Improve citation precision/recall. The preliminary v1.2 results were 76% for Llama and 80% for Qwen.
- [ ] Implement and evaluate a bounded evidence-only repair/regeneration step for incomplete supported drafts, or keep abstaining. It must never invent missing facts, and the final output must pass the safety, completeness and citation allow-list gates.
- [ ] Human-adjudicate every claim against the exact cited evidence using [ANSWER_ADJUDICATION_TEMPLATE.md](ANSWER_ADJUDICATION_TEMPLATE.md).
- [ ] Add independent semantic entailment scoring and false-approval measurement; lexical fact-group coverage and citation-ID overlap are not entailment.
- [ ] Expand beyond the 25-case synthetic set with independently authored, representative and permission-cleared support cases.
- [ ] Define answer-quality acceptance thresholds only after human adjudication. Keep customer-facing use disabled until the thresholds pass.

### 2. Security and audit integrity

- [ ] Implement password reset, MFA enrollment/recovery and all-session revocation.
- [ ] Make audit history tamper-evident (for example, hash chaining plus restricted database permissions/triggers); current application-level append-only behavior is not protection against privileged database edits.
- [ ] Stress-test Redis throttling with multiple concurrent clients and workers.
- [ ] Validate trusted proxy CIDRs, forwarded-header behavior, HTTPS, cookie domain/path, CSRF protections, CSP and allowed origins in the actual target deployment.
- [ ] Review deployed PostgreSQL runtime role grants and RLS policies, including cross-tenant read/write attempts for every tenant-owned table.
- [ ] Rehearse Alembic upgrades and rollback against a backed-up copy of the intended production database.

### 3. Operations and production readiness

- [ ] Choose and provision staging/production hosting, PostgreSQL, Redis, domains and TLS. No production infrastructure is currently connected.
- [ ] Add CI/CD deployment, environment/secrets management, health checks and staging smoke tests.
- [ ] Implement automated backups, restore drills, retention and deletion policies.
- [ ] Add structured logs, request IDs, metrics, traces, alerting and incident runbooks.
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

1. The fresh v1.2 live evaluations pass pre-agreed answerability, false-answer, false-abstention, completeness and citation thresholds.
2. Human adjudication confirms claim-to-citation support and no unresolved critical safety failures remain.
3. Security controls, audit integrity, database roles, session recovery and deployment hardening are verified in staging.
4. Backups are restored successfully in a rehearsal; monitoring and incident response are operational.
5. A representative concurrent PostgreSQL benchmark and accessibility/manual product review pass.
6. The owner explicitly approves the pilot and any messaging integration. Human approval remains in force unless separately and explicitly changed through a reviewed policy decision.

**Current release disposition: blocked.** The application is a tested engineering MVP, not a production-ready autonomous support system.
