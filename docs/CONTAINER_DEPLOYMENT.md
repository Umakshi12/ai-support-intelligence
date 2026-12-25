# Local container stack

This repository includes a Docker Compose stack for a production-shaped local environment: Next.js, FastAPI, PostgreSQL and Redis. It is a local/staging foundation, not a production deployment recipe.

## Prerequisites

- Docker Engine with the Compose plugin.
- A local Ollama service if you want local model-backed answer generation. The API can start without Ollama, but generation requests will not succeed until a reachable model is available.

## Configure and start

1. Copy the example environment file: `cp .env.docker.example .env`.
2. Replace every placeholder. Use a unique, URL-safe PostgreSQL password, a random `AUTH_SECRET_KEY` of at least 32 characters (64+ recommended), and a high-entropy bootstrap token.
3. Start the stack: `docker compose up --build -d`.
4. Check service health: `docker compose ps`.
5. Open the reviewer workspace at `http://localhost:3000`.

The API runs Alembic migrations before starting. PostgreSQL and Redis are internal-only services; the API is also internal-only in this local Compose topology. Only the web service publishes a host port.

## Bootstrap the first tenant administrator

Use the API from the host through a temporary local port-forward or run the bootstrap request from inside the API container. For example:

```bash
docker compose exec api python -c 'import urllib.request, json; body=json.dumps({"bootstrap_token":"REPLACE_WITH_AUTH_BOOTSTRAP_TOKEN","tenant_id":"demo","email":"admin@example.com","password":"REPLACE_WITH_A_LONG_PASSWORD","role":"admin"}).encode(); req=urllib.request.Request("http://127.0.0.1:8000/api/v1/auth/bootstrap", data=body, headers={"Content-Type":"application/json"}); print(urllib.request.urlopen(req).read().decode())'
```

Replace the example values before running the command. Do not paste secrets into shared terminals or commit them. After bootstrapping, rotate or remove the bootstrap secret and keep the value protected; the bootstrap endpoint is not a substitute for a managed provisioning workflow.

## Operational behavior

- `/health` is a process liveness probe.
- `/ready` checks database connectivity and returns HTTP 503 when the database is unavailable.
- API startup applies versioned Alembic migrations; `AUTO_CREATE_SCHEMA` is disabled.
- Redis is required in production mode for shared authentication throttling. Redis throttling fails closed when unavailable.
- Request correlation is returned in `X-Request-ID`; request logs include method, path, status and duration, not request bodies.
- PostgreSQL and Redis data persist in named Docker volumes.

## Important production gaps

Before exposing this stack to the public internet, add a managed TLS reverse proxy, strict host/origin and cookie/CSRF/CSP configuration, trusted proxy CIDRs, non-root/secret management review, database runtime grants, backups and restore drills, external monitoring/alerting, network policies, image scanning and a documented upgrade/rollback process. Do not expose PostgreSQL, Redis or the API directly. Do not enable customer messaging or automated sending. Human approval remains mandatory.
