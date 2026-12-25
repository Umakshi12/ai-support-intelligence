# Local container stack

This repository includes a Docker Compose stack for a production-shaped local environment: Next.js, FastAPI, PostgreSQL and Redis. It is a local/staging foundation, not a production deployment recipe.

## Prerequisites

- Docker Engine with the Compose plugin.
- A local Ollama service if you want local model-backed answer generation. The API can start without Ollama, but generation requests will not succeed until a reachable model is available.

## Configure and start

1. Copy the example environment file: `cp .env.docker.example .env`.
2. Replace every placeholder. Use separate unique, URL-safe passwords for the PostgreSQL migration owner and the application runtime role, a random `AUTH_SECRET_KEY` of at least 32 characters (64+ recommended), and a high-entropy bootstrap token. The first database initialization creates the restricted runtime role from `APP_DB_USER` / `APP_DB_PASSWORD`.
3. Start the stack: `docker compose up --build -d`.
4. Check service health: `docker compose ps`.
5. Open the reviewer workspace at `http://localhost:3000`.

A one-shot `migrate` service runs Alembic using the database owner credentials, then removes UPDATE/DELETE/TRUNCATE privileges from the runtime role on `review_audit_events`. The API starts only after migration succeeds and connects using the separate non-superuser runtime role. PostgreSQL and Redis are internal-only services; the API is also internal-only in this local Compose topology. Only the web service publishes a host port. The initialization script runs only for a fresh PostgreSQL data volume; if you already have an older local volume, back it up and recreate it for this demo stack or provision the runtime role and grants manually before starting.

## Bootstrap the first tenant administrator

Use the API from the host through a temporary local port-forward or run the bootstrap request from inside the API container. For example:

```bash
docker compose exec api python -c 'import urllib.request, json; body=json.dumps({"bootstrap_token":"REPLACE_WITH_AUTH_BOOTSTRAP_TOKEN","tenant_id":"demo","email":"admin@example.com","password":"REPLACE_WITH_A_LONG_PASSWORD","role":"admin"}).encode(); req=urllib.request.Request("http://127.0.0.1:8000/api/v1/auth/bootstrap", data=body, headers={"Content-Type":"application/json"}); print(urllib.request.urlopen(req).read().decode())'
```

Replace the example values before running the command. Do not paste secrets into shared terminals or commit them. After bootstrapping, rotate or remove the bootstrap secret and keep the value protected; the bootstrap endpoint is not a substitute for a managed provisioning workflow.

## Operational behavior

- `/health` is a process liveness probe.
- `/ready` checks database connectivity and returns HTTP 503 when the database is unavailable.
- The dedicated migration job applies versioned Alembic migrations; the API process does not have schema-owner credentials and `AUTO_CREATE_SCHEMA` is disabled.\n- The runtime DB role has ordinary application DML privileges but is explicitly denied UPDATE, DELETE and TRUNCATE on `review_audit_events`.
- Redis is required in production mode for shared authentication throttling. Redis throttling fails closed when unavailable.
- Request correlation is returned in `X-Request-ID`; request logs include method, path, status and duration, not request bodies.
- PostgreSQL and Redis data persist in named Docker volumes.

## Important production gaps

Before exposing this stack to the public internet, add a managed TLS reverse proxy, strict host/origin and cookie/CSRF/CSP configuration, trusted proxy CIDRs, non-root/secret management review, managed runtime-role provisioning outside the local Compose example, backups and restore drills, external monitoring/alerting, network policies, image scanning and a documented upgrade/rollback process. Do not expose PostgreSQL, Redis or the API directly. Do not enable customer messaging or automated sending. Human approval remains mandatory.
