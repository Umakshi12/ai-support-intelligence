# Architecture

## Current implementation
A modular FastAPI application with Pydantic schemas, SQLAlchemy persistence for knowledge sources, chunks and embedding vectors, and a temporary in-memory ticket repository.

## Target architecture
- Next.js + TypeScript: ticket inbox, ticket detail, reviewer workspace and analytics.
- FastAPI: API boundary, validation, workflow orchestration and domain services.
- PostgreSQL: durable tickets, users, documents, review decisions and audit events.
- pgvector: candidate future backend, not implemented. Adopt only when corpus-size and latency measurements justify it.
- FastEmbed local model: CPU-friendly embeddings to minimize recurring API cost.
- Configurable local LLM: response generation experiments after retrieval and evidence quality are reviewed.
- Redis: background ingestion and evaluation jobs when needed.

## Knowledge ingestion and lifecycle
1. Upload PDF, DOCX or UTF-8 TXT.
2. Validate extension, signature and size; parse in memory.
3. Normalize text and split into deterministic overlapping chunks.
4. Fingerprint original bytes with SHA-256.
5. Persist a source record and chunk rows in one SQLAlchemy transaction.
6. Deduplicate identical content per tenant; increment version for changed content under the same filename.
7. Soft-delete sources so normal retrieval excludes them while preserving lifecycle history.

## Retrieval flow (v0.6.0)
1. Client calls the tenant indexing endpoint after ingestion to create local FastEmbed vectors.
2. Semantic retrieval embeds the query and computes exact cosine similarity against that tenant's active chunks.
3. Lexical retrieval tokenizes text and computes BM25 scores over active tenant chunks.
4. Hybrid retrieval combines semantic and BM25 ranked lists with reciprocal-rank fusion (RRF).
5. Search returns top-K chunk/source metadata and strategy-specific scores.
6. Evaluation compares semantic, lexical and hybrid retrieval on a 20-query synthetic dataset using Precision@3, Recall@3, MRR@3 and HitRate@3.

## Real-model benchmark (2026-12-22)
The manually triggered workflow `.github/workflows/retrieval-benchmark.yml` completed successfully in [GitHub Actions run 51015014022](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51015014022). It loaded the configured FastEmbed model and evaluated 20 synthetic queries (19 answerable, one unanswerable).

| Strategy | Precision@3 | Recall@3 | MRR@3 | HitRate@3 |
|---|---:|---:|---:|---:|
| Semantic | 0.3333 | 0.9500 | **0.9500** | 0.9500 |
| BM25 lexical | 0.2833 | 0.8000 | 0.7167 | 0.8000 |
| Hybrid RRF | 0.3333 | 0.9500 | 0.8167 | 0.9500 |

Semantic ranked the first relevant result highest on average for this fixture. Hybrid tied semantic on recall and hit rate but had a lower MRR. The benchmark does not justify changing the hybrid API default because the fixture is small and labels are not independently adjudicated. Full summary: [retrieval benchmark report](../reports/retrieval-evaluation-2026-12-22.md).

## Ranking details
- BM25 uses k1=1.5 and b=0.75 with lower-case alphanumeric tokenization.
- RRF uses reciprocal-rank contributions with k=60; it avoids directly adding scores from incomparable ranking systems.
- Semantic scores are cosine similarity values.
- Lexical and semantic candidate lists may differ when embeddings are only partially indexed; hybrid fusion includes candidates from either list.
- The current implementation is exact and in-process. It is a baseline, not a large-scale search engine.
- The evaluation fixture includes near-misses, one query with multiple relevant documents and one unanswerable query. Labels are synthetic and not independently adjudicated.
- The unanswerable query still receives top-K candidates; no abstention classifier or confidence gate exists.

## Grounded answer drafting flow (Milestone 7; automated tests passed in GitHub Actions run [51018419826](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51018419826))
1. The draft endpoint validates the request and runs the existing tenant-filtered retrieval strategy.
2. If no chunks are retrieved, the service returns a deterministic insufficient-evidence escalation without calling an LLM.
3. Otherwise, a provider interface passes the query and retrieved chunks to local Ollama by default (`OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_TIMEOUT_SECONDS`).
4. The prompt treats retrieved document text as untrusted data and asks for JSON containing answer, evidence status, citations and escalation reason.
5. The backend validates the response and allow-lists citation IDs against the exact retrieved chunk IDs.
6. Missing citations, malformed citations, unknown citation IDs, empty answer text or a model-reported insufficient result become a deterministic escalation response.
7. Successful drafts return source/chunk identifiers and original character offsets, with `review_status=pending_review` and `send_allowed=false`.

### Trust and failure behavior
- The generation provider has no send capability and the endpoint does not integrate with email/chat channels.
- Citation allow-listing guarantees only that cited IDs were among retrieved candidates. It does not establish that the cited text entails each answer claim.
- Model-reported evidence sufficiency is not calibrated or independently checked. A retrieved but irrelevant chunk can still be cited by a faulty model.
- No persistent draft/review records, reviewer identity, audit trail or server-side send gate exist yet.
- Empty retrieval is deterministic abstention; semantic near-miss abstention still depends on model judgment and needs a stronger evaluated gate.

## Request flow
Ticket intake -> validation -> classification -> retrieval -> grounded draft -> quality gate -> human review -> approved response record.

## Trust boundaries
- Customer text and uploaded documents are untrusted input.
- Retrieved text is evidence, not executable instruction.
- Model output is untrusted until validated and reviewed.
- The backend must reject any send action without a valid approval record.
- Current tenant_id request parameters are development-only partition keys. A verified authenticated principal must supply tenant identity before multi-user exposure.

## Decisions
1. Modular monolith first: lower operational overhead while boundaries remain explicit.
2. SQLAlchemy with SQLite locally and PostgreSQL as the intended shared relational store.
3. Local embedding model via FastEmbed: no per-request embedding API bill; first model load requires model download access.
4. BM25 + semantic RRF remains available as a hybrid option, but measured performance on this small fixture does not show an aggregate improvement over semantic retrieval.
5. Keep JSON vector storage and exact scoring until corpus and latency measurements justify pgvector; no scaling claims are made.
6. Human approval by default: safer and aligned with product requirements; every draft is marked pending review and cannot be sent.
7. Local Ollama is the default generation provider to avoid a hosted per-token API dependency; actual model availability and quality require local setup and evaluation.
8. Citation IDs are validated against retrieved candidates, but semantic faithfulness verification remains future work.
9. Keep tenant identity out of caller trust until authentication and authorization are implemented.


## Identity and authorization foundation (Milestone 8A)

The identity module stores a user ID, tenant ID, unique email, salted password hash, role and active flag. The bootstrap endpoint requires an environment-provided provisioning secret and allows one initial account per tenant. Login issues a one-hour HS256 bearer token. Authenticated dependencies verify the signature/expiry and reload the account from SQL storage, rejecting inactive accounts or stale tenant/role claims.

Roles introduced: admin, reviewer, agent. A reviewer dependency is available for review endpoints to be added in the next stage.

**Current limitation:** existing knowledge and ticket routes still use the legacy caller-supplied tenant_id pattern and are not yet protected by this identity layer. Therefore authentication does not yet make the application safe for external or customer-data use. The next implementation stage must derive tenant scope from the verified principal on every data route and add cross-tenant denial tests before review records are introduced.


## Authenticated tenant boundary (Milestone 8B)

Every knowledge data operation (source upload/list/read/delete, index, search and answer draft) now depends on the verified database-backed user principal. Services receive tenant_id only from user.tenant_id, not a request query or multipart field. A caller may send a tenant_id query/form field, but it cannot alter the principal-derived scope. The stateless /knowledge/preview parser remains public because it does not access persisted tenant data.

Ticket validate/create/read routes also require a bearer token. The local in-memory ticket store is keyed by (tenant_id, ticket_id), and retrieval uses the authenticated tenant.

The boundary is application-enforced, not PostgreSQL RLS. Tickets remain non-durable in memory. Bootstrap provisions one initial account per tenant; invitations and role management are not implemented. No persistent reviewer workflow or send action exists. Add Alembic migrations, PostgreSQL RLS, rate limiting, MFA/session revocation and a security review before production exposure.


## Tenant user management (Milestone 8C1)

The `user_accounts` table remains the source of truth for tenant membership and role. A new `user_invitations` table stores tenant ID, invited email, invited role, inviter user ID, SHA-256 token hash, expiry and acceptance timestamp. Raw invitation tokens are returned once to the creating admin and are not persisted.

Only an authenticated `admin` can list tenant members, create invitations, change member roles or activate/deactivate accounts. Invitation acceptance is public but requires the high-entropy invitation token and a new password. The invitation is tenant-bound and role-bound. Existing authentication continues to reload the account from the database, so changed roles or deactivated accounts invalidate existing access tokens.

The API does not send invitation email. The create response marks delivery as `not_sent`. The current last-admin guard is implemented in application logic; concurrent admin role/deactivation changes have not been stress-tested. PostgreSQL RLS, migrations, rate limiting, MFA and production security review remain outstanding.


## Persistent review workflow (Milestone 8C2)

Two tables are added:
- `answer_drafts`: tenant/creator ownership, query, immutable original answer, editable current answer, evidence status, citations, retrieved evidence snapshot, provider/model metadata, escalation state, review state, reviewer identity/time and approved-content hash.
- `review_audit_events`: tenant/draft/actor, event type, status transition, before/after content hashes, exact content snapshot, event metadata and timestamp.

Draft generation creates the draft and its initial audit event. Reviewer/admin routes are tenant-scoped. Pending drafts may be edited; edits preserve the original answer and append an event. Approval is blocked unless evidence is marked supported, escalation is false and citations exist. Approval stores SHA-256 of the exact final text. Rejected and approved drafts are locked against further edits/decisions. Insufficient evidence cannot be approved.

Audit immutability is currently an application-level convention: there are no update/delete endpoints for audit events, but privileged direct database access can alter them. A cryptographic hash chain, database permissions/triggers and tamper-evidence verification remain future hardening.

The M8C3 policy endpoint `POST /api/v1/reviews/drafts/{draft_id}/send-authorization` verifies tenant ownership, approved state, supported evidence, no escalation, an active approving reviewer, the current content hash, byte-for-byte requested text equality and the matching latest approval audit event. It returns `authorized_for_send=true` only as a policy decision, while `message_delivery_enabled=false` and `message_sent=false`. It does not send or enqueue messages. `send_allowed` remains false on draft records. Audit events are still not tamper-evident against privileged database access; hash chaining and DB-level controls remain future work.
