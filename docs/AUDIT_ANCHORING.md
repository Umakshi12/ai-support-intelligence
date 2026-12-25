# Independent review-audit anchoring

The application stores a per-draft SHA-256 hash chain. The chain detects edits and broken interior links, but a database administrator could truncate the tail or rewrite the entire chain. This utility creates a signed snapshot of each draft's current chain head so a later verification can detect removal or replacement of an anchored head.

## Security model

- The manifest is HMAC-SHA-256 signed with `AUDIT_ANCHOR_HMAC_KEY` (at least 32 bytes).
- Keep that key outside the application database and outside the database administrator's access boundary. Prefer a dedicated scheduled job identity or secret manager.
- Copy each exported manifest to independent, access-controlled, versioned or object-locked storage. Do not store the only copy on the database host or in the same database.
- The signature detects manifest modification. It does not encrypt the manifest.
- The database verification checks that each previously anchored event hash still exists for the same tenant and draft and that the chain has not become shorter than the anchored count. Continue running the application's per-draft chain verifier to detect broken interior links.
- A compromised anchor-signing key or compromised independent storage can defeat this control. Rotate keys with a documented overlap and preserve historical manifests.

## Requirements

Install the backend dependencies and configure:

- `DATABASE_URL`: PostgreSQL connection string with read access to all review audit events that need anchoring.
- `AUDIT_ANCHOR_HMAC_KEY`: independent signing key, minimum 32 UTF-8 bytes.

The job must have a database role that can read all required audit rows but cannot modify them. Do not grant superuser or BYPASSRLS just to make this script work; design and verify a narrowly scoped cross-tenant read path for the anchor job.

## Export an anchor

From the `backend/` directory:

```bash
python scripts/audit_anchor.py export --output /secure/staging/audit-anchor-$(date -u +%Y%m%dT%H%M%SZ).json
```

The file is created with owner-only permissions. Immediately transfer it to independent immutable/versioned storage and verify that the uploaded object is retrievable. Schedule exports at a cadence appropriate to the audit risk; daily is a starting point, not a universal requirement.

## Verify against the live database

Retrieve a previously stored manifest from independent storage, then run:

```bash
python scripts/audit_anchor.py verify --input /secure/staging/audit-anchor-20261225T000000Z.json
```

Exit codes:
- `0`: signature is valid and all anchored heads are present.
- `1`: configuration, file, signature or database operation failed.
- `2`: one or more anchored heads are missing or the anchored history is shorter than recorded.

A successful anchor check is not a complete audit review. Also run `GET /api/v1/reviews/drafts/{id}/events/verify` for each relevant draft (or an authorized batch verifier) to validate every interior link. Investigate every mismatch as a security incident; do not overwrite the older manifest.

## Operational release gate

- [ ] Provision an independent signer identity and secret-manager key.
- [ ] Provision a least-privilege read-only PostgreSQL role with an approved RLS strategy.
- [ ] Schedule anchor exports and retain immutable/versioned copies in a separate failure domain.
- [ ] Alert on missing scheduled exports and any verification mismatch.
- [ ] Test a simulated tail deletion in a disposable PostgreSQL database and confirm the old manifest detects it.
- [ ] Test interior-event mutation with the application chain verifier.
- [ ] Document key rotation, retention, restore and incident response.

The repository CI tests canonical signing and manifest tamper detection. They do not prove independent storage, scheduler reliability, production RLS access or a real PostgreSQL tail-deletion drill. Those remain deployment tasks.
