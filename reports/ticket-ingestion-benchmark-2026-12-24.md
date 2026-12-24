# 1,000-ticket API ingestion benchmark - 2026-12-24

## Result

<badge> </badge>
The sequential synthetic-ticket API exercise **passed** in [GitHub Actions run 51557282393](https://github.com/Umakshi12/ai-support-intelligence/actions/runs/51557282393).

- Code commit: `7fc33047b310ba33b9e4db4639b48e22c70ca8e4`
- Corpus: 1,000 synthetic SaaS tickets, seed 42
- Dataset SHA-256: `7f7d1ba013f794c41f5589d8c80c817bd9a30e82341f05770e5f3d6df668c929`
- Runtime: GitHub-hosted runner, one process, temporary SQLite database
- Artifact: `ticket-ingestion-benchmark`, ID `17755958513`, 30-day retention

## Workload and checks

- Created 1,000 tickets through authenticated `POST /api/v1/tickets`.
- Listed all 1,000 tickets through paginated tenant-scoped `GET /api/v1/tickets`.
- Applied 100 valid `received → validated` status transitions.
- Verified the ticket's creation and transition events were persisted.
- Verified another tenant could not read the ticket, its events, or list its records.
- Verified `human_approval_required=true` on every created ticket.
- Verified message delivery remained disabled.

## Observed timings

| Operation | P50 | P95 |
|---|---:|---:|
| Ticket create request | 8.629 ms | 9.992 ms |
| Ticket list page (100 rows) | 6.813 ms | 8.725 ms |
| Status transition | 8.875 ms | 9.590 ms |

Mean create request latency: 8.819 ms. Sequential request throughput during the measured create loop: 113.39 requests/second.

## Interpretation and limits

This is a reproducible **functional and sequential SQLite baseline**, not a production load test. It does not measure concurrent traffic, PostgreSQL throughput, connection pool behavior, LLM generation, retrieval quality, answer faithfulness, queueing, external delivery or production hardware. The generated ticket text and annotations are synthetic templates and have not been independently adjudicated.

Do not use these timings as an SLA or production capacity claim. Next performance work should repeat the workload against PostgreSQL with concurrency levels, realistic connection pooling, sustained duration, memory/CPU observation and failure/retry tests.

Customer messaging was not enabled or connected. Human approval remains mandatory.
