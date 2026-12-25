# Render + Gmail + Cloudflare R2 staging setup

**Status:** configuration prepared; not deployed and no external services have been provisioned.  
**Target region:** Singapore (nearest supported Render region to India).  
**Safety:** customer messaging remains disabled; reviewer approval remains mandatory.

## Architecture

- `ai-support-reviewer`: Next.js reviewer/admin workspace.
- `ai-support-api`: FastAPI API, with `/ready` health check; Alembic migrations are run by a trusted operator before the app services are deployed.
- Render PostgreSQL 16: staging database.
- Render Key Value: shared Redis for production-mode rate limiting.
- Gmail SMTP: password-reset email only, explicitly disabled until the owner enables it.
- Cloudflare R2: encrypted off-site PostgreSQL backup archives.

The checked-in `render.yaml` provisions only PostgreSQL and Redis. Redis is configured with `ipAllowList: []`, which keeps it on Render's private network rather than exposing a public allow-list. `render-services.yaml` is a separate second-stage blueprint for the API and reviewer frontend. Import the first file, provision the restricted DB role and apply migrations, then import the second file. Neither file creates resources until imported and explicitly approved in Render. Review all resource plans and estimated charges before approval.

## Important database privilege gate

The API receives only `APP_DATABASE_URL`, a manually supplied restricted runtime-role URL. The Render database-owner URL is deliberately not included in any application service environment. `render.yaml` is stage 1 (datastores only); after it is provisioned, run `backend/scripts/render_prepare_db.py` from a trusted operator machine using `MIGRATION_DATABASE_URL`, `APP_DB_USER` and `APP_DB_PASSWORD` held in that machine's environment. Phase `before` creates/hardens the runtime role, Alembic runs with the owner URL, and phase `after` grants table/sequence privileges while denying UPDATE/DELETE/TRUNCATE on `review_audit_events`. The helper checks the role is neither SUPERUSER nor BYPASSRLS. Then derive the restricted role connection URL and enter only that value as Render's `APP_DATABASE_URL` when importing `render-services.yaml`. Never put the migration-owner URL in an API or frontend service environment.

The frontend container deliberately does not bake in a local `BACKEND_API_URL`; `frontend/lib/server-session.ts` resolves `BACKEND_API_HOSTPORT` at runtime for Render's private service network. Keep the frontend and API in the same Render workspace/region.

The database runtime role must not be a superuser and must not have `BYPASSRLS`. Keep migrations separate from API startup.

## Render setup

### Stage 1: create PostgreSQL and Redis only

1. Push the repository with `render.yaml` to the default branch.
2. In Render, create a Blueprint from this repository and select `render.yaml`.
3. Review the PostgreSQL 16 and Redis resource plans, Singapore region and recurring charges. Approve only the datastore resources.
4. Open the PostgreSQL Connect panel and retrieve its **internal** owner connection URL. Keep it in a trusted operator secret manager or local environment; never paste it into chat or store it in an application service.
5. Run the database owner/runtime split procedure below from a trusted operator machine. This provisions the restricted API role, applies migrations as owner, then verifies the runtime grants.
6. Derive the restricted runtime URL and keep it ready for Render's `APP_DATABASE_URL` secret.

### Database owner/runtime split (required before app services)

1. From a trusted operator machine, export `MIGRATION_DATABASE_URL` (Render's internal owner connection string), `APP_DB_USER=ai_support_runtime`, and a long random `APP_DB_PASSWORD`. Do not place the owner URL in Render's API environment or GitHub repo.
2. From the repository's `backend/` directory run `python scripts/render_prepare_db.py --phase before`.
3. Run `alembic upgrade head` with `MIGRATION_DATABASE_URL` set to the owner URL. The repository's Alembic environment reads this variable.
4. Run `python scripts/render_prepare_db.py --phase after` with the same operator-only environment. The helper checks the runtime role is not superuser/BYPASSRLS and removes UPDATE/DELETE/TRUNCATE on the review audit table.
5. Build the restricted runtime URL from the same host/database with username `ai_support_runtime`, the runtime password and SQLAlchemy driver `postgresql+psycopg`. In a trusted local shell with those variables securely injected, use `make_url(MIGRATION_DATABASE_URL).set(drivername="postgresql+psycopg", username=APP_DB_USER, password=APP_DB_PASSWORD).render_as_string(hide_password=False)`. Store only that URL as Render's `APP_DATABASE_URL` secret.
6. Keep the owner URL and runtime password in a secure operator secret manager. Do not paste either into chat, source control or build logs.

### Stage 2: deploy API and reviewer frontend

1. Import `render-services.yaml` as a second Blueprint in the same Render workspace and Singapore region.
2. When prompted, enter the restricted runtime-role URL as `APP_DATABASE_URL`; do not enter the owner URL.
3. Enter `MFA_ENCRYPTION_KEY`, Gmail SMTP secrets, and the reviewer app's actual HTTPS `FRONTEND_BASE_URL`.
4. The Blueprint wires `BACKEND_API_HOSTPORT` from Render's API service `hostport` property. The Next.js BFF builds its private HTTP URL server-side; do not expose PostgreSQL or Redis publicly.
5. Verify `/health` and `/ready`, run the browser login/reviewer E2E checks, and confirm tenant isolation and approval authorization against the staging PostgreSQL instance.
6. Create the first tenant admin using the one-time bootstrap token from Render's secret environment. Rotate/remove the bootstrap token after use. Never send it in chat or commit it.

Render's Blueprint supports managed Postgres/Key Value references, generated secrets and manually entered secret variables. Review the official [Blueprint specification](https://render.com/docs/blueprint-spec) and [environment variable guidance](https://render.com/docs/configure-environment-variables).

## Gmail SMTP (password recovery only)

The application already supports SMTP STARTTLS for password recovery. Gmail's SMTP endpoint is `smtp.gmail.com:587` with STARTTLS.

Configure these API environment variables in Render:
- `SMTP_HOST=smtp.gmail.com`
- `SMTP_PORT=587`
- `SMTP_USE_TLS=true`
- `SMTP_USERNAME`: the dedicated sending Gmail/Workspace address.
- `SMTP_PASSWORD`: an app password, if the Google account is eligible and 2-Step Verification is enabled; otherwise use an approved Google Workspace SMTP/OAuth arrangement.
- `EMAIL_FROM`: the sender address authorized by the account.
- `FRONTEND_BASE_URL`: reviewer app's HTTPS URL.
- Keep `PASSWORD_RESET_EMAIL_ENABLED=false` until sender identity, account security, and a test recipient have been verified. Then enable only for a controlled staging test.

Do not use a normal Google account password. Do not send credentials through ChatGPT. Google's current [Gmail SMTP documentation](https://developers.google.com/workspace/gmail/imap/imap-smtp) lists port 587 with STARTTLS. The current code sends password-reset links only; it does not send ticket replies or customer support responses.

## Cloudflare R2 encrypted backups

Create a **private** R2 bucket dedicated to database backups. Create an R2 API token restricted to that bucket with Object Read & Write permissions. Do not use an account-wide token when a bucket-scoped token is available.

The backup container uses PostgreSQL 16 client tools, `age` encryption and the AWS CLI's S3-compatible interface. It encrypts each PostgreSQL custom-format dump before upload. The age public recipient is safe to configure in the job; retain the matching private identity offline or in a separate recovery vault, never in the backup job.

Configure the scheduled backup job with:
- `DATABASE_URL`: a read-only/backup role URL with permission to dump the required schema/data.
- `R2_ENDPOINT=https://<ACCOUNT_ID>.r2.cloudflarestorage.com`
- `R2_BUCKET`: the private bucket name.
- `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`: bucket-scoped R2 credentials.
- `AWS_DEFAULT_REGION=auto`
- `AGE_RECIPIENT`: public age recipient string.

The uploader stores encrypted `.dump.age`, checksum and manifest objects under `postgres/`. The private key is not present in the runtime. Before relying on this process, test download, checksum verification, offline decryption and restore into an isolated PostgreSQL 16 database.

### Scheduling and retention

Do not create a production schedule until the first manual upload and full restore drill pass. Then create a Render Cron Job using `scripts/backup/Dockerfile`, schedule daily at a low-traffic UTC time, and supply the variables above as Render secrets. Configure an R2 lifecycle rule for the `postgres/` prefix after agreeing a retention policy (for example, daily and monthly retention); confirm that lifecycle deletion cannot remove the only known-good recovery point.

### Restore outline

1. Download the encrypted archive and its checksum from R2.
2. Verify the encrypted object's SHA-256 checksum.
3. Decrypt it with the offline age identity.
4. Verify the decrypted PostgreSQL archive with `pg_restore --list`.
5. Restore only to a separately provisioned recovery database using the guarded `scripts/restore_postgres.sh`.
6. Apply/verify Alembic state and run tenant-isolation, authentication, review audit-chain and application smoke tests.
7. Record measured RPO/RTO before approving recovery.

Cloudflare's [R2 S3 API guide](https://developers.cloudflare.com/r2/get-started/s3/) documents the endpoint and bucket-scoped S3 credentials. R2 access keys are secrets and must remain in Render's secret store.

### Manual R2 recovery commands

Run these only on a trusted recovery machine with the AWS CLI, `age`, PostgreSQL 16 client tools and the offline age identity available:

```bash
aws --endpoint-url "$R2_ENDPOINT" s3 cp "s3://$R2_BUCKET/postgres/<backup>.dump.age" ./backup.dump.age
aws --endpoint-url "$R2_ENDPOINT" s3 cp "s3://$R2_BUCKET/postgres/<backup>.dump.age.sha256" ./backup.dump.age.sha256
sha256sum -c ./backup.dump.age.sha256
age --decrypt --identity /secure/offline/age-identity.txt --output ./backup.dump ./backup.dump.age
pg_restore --list ./backup.dump
```

Only after verifying the intended isolated recovery database, use the guarded restore script with `BACKUP_FILE=./backup.dump`, `RESTORE_TARGET_DATABASE_URL` and the exact confirmation phrase documented in [BACKUP_RESTORE.md](BACKUP_RESTORE.md). Never restore directly over the live staging database during a drill.

## Remaining owner inputs (never paste secrets here)

- Confirm the Render Blueprint resource plan and approve any recurring charges.
- Add the restricted runtime database URL and dedicated MFA encryption key in Render.
- Verify the Gmail sender account and create an appropriate app password/OAuth setup.
- Create the private R2 bucket and bucket-scoped API token.
- Generate an age key pair locally; store the private identity offline.
- Set actual Render reviewer URL and verify private API hostname.

## Staging exit criteria

- [ ] Render services provisioned in the approved region and plan.
- [ ] API uses a non-superuser, non-BYPASSRLS database role; RLS tenant isolation tests pass against staging.
- [ ] Alembic migration runs as owner before API starts.
- [ ] Frontend BFF reaches API only over Render private networking.
- [ ] HTTPS, cookie, CSRF/origin, CSP and trusted proxy configuration reviewed.
- [ ] Gmail password-reset test sent only to an owner-controlled test mailbox; no customer messaging.
- [ ] Encrypted R2 upload/download/decrypt/restore drill passes.
- [ ] Monitoring, alerting, rollback and backup retention are configured.
- [ ] Human approval remains required and ticket send/delivery capability remains disabled.

This staging setup does not make the product production-ready or authorize real customer data, customer-facing pilots, or autonomous responses.


## Configuration validation

The Render configuration workflow parses both Blueprint files, asserts Redis has an empty/private `ipAllowList`, checks the frontend API service reference uses `hostport`, compiles the database-role helper, runs shell syntax checks, and builds the encrypted-backup container. These checks validate repository configuration; they do not provision Render resources or prove live service connectivity.
