# API observability

The API provides three layers of operational signals:

1. `/health` is a liveness check. It only confirms that the process responds.
2. `/ready` is a readiness check. It confirms the configured database accepts a simple query.
3. Structured request logs include a validated `X-Request-ID`, method, route path, status and duration. Do not log authorization headers, cookies, request bodies or customer ticket content.

## Prometheus metrics

The API records:
- `ai_support_http_requests_total{method,route,status}`
- `ai_support_http_request_duration_seconds{method,route}`

Route labels use framework route templates rather than concrete request URLs to avoid high-cardinality ticket/user identifiers.

The `/metrics` endpoint is disabled by default and returns 404 unless `METRICS_ENABLED=true`. When enabled, it exposes Prometheus text format. **Only enable it behind a private monitoring network or authenticated internal ingress.** Do not publish it directly to the public internet.

Example local scrape check:

```bash
cd backend
METRICS_ENABLED=true uvicorn app.main:app --host 127.0.0.1 --port 8000
curl http://127.0.0.1:8000/metrics
```

## What is not included

The endpoint does not create a Prometheus server, Grafana dashboards, external error tracking, paging, uptime checks, distributed tracing, SLOs or incident response automation. Those require an operator-selected monitoring provider, credentials, network policy and alert ownership.

## Production rollout checklist

- [ ] Keep `/metrics` disabled until private ingress and scrape identity are configured.
- [ ] Provision Prometheus-compatible scraping or a managed metrics collector.
- [ ] Add dashboards for request rate, error rate, latency percentiles, database readiness and Redis throttling failures.
- [ ] Configure alerts with an on-call owner, thresholds, deduplication and runbook links.
- [ ] Add external uptime checks for public health/readiness endpoints without exposing internal metrics.
- [ ] Add external error reporting with PII/body/header scrubbing.
- [ ] Test alert delivery and incident escalation before pilot traffic.
- [ ] Set log retention, access control and redaction policy.

Automated endpoint tests validate the metrics format and the default-off behavior. They do not establish production monitoring coverage or alert delivery.
