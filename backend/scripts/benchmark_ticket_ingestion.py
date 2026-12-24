"""Exercise the tenant-scoped ticket API with 1,000 synthetic records.

This is a sequential in-process SQLite benchmark on the GitHub runner, not a
production throughput or concurrency test. It never calls an external service.
"""
import argparse
import hashlib
import json
import math
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))


def percentile(values: list[float], quantile: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = max(0, min(len(ordered) - 1, math.ceil(quantile * len(ordered)) - 1))
    return ordered[index]


def read_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def run(dataset_path: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="support-ticket-benchmark-") as directory:
        database_path = Path(directory) / "benchmark.sqlite"
        os.environ["DATABASE_URL"] = f"sqlite:///{database_path.as_posix()}"
        os.environ["AUTO_CREATE_SCHEMA"] = "true"
        os.environ["APP_ENV"] = "development"
        os.environ["AUTH_BOOTSTRAP_TOKEN"] = "benchmark-bootstrap-token-2026"
        os.environ["AUTH_SECRET_KEY"] = "benchmark-signing-key-with-more-than-32-chars"

        from fastapi.testclient import TestClient
        from app.main import app

        rows = read_rows(dataset_path)
        if len(rows) != 1000:
            raise AssertionError(f"Expected 1000 dataset records, got {len(rows)}")

        client = TestClient(app)
        bootstrap = client.post("/api/v1/auth/bootstrap", json={
            "bootstrap_token": os.environ["AUTH_BOOTSTRAP_TOKEN"],
            "tenant_id": "synthetic-benchmark-tenant",
            "email": "benchmark-admin@example.invalid",
            "password": "benchmark-only-password-2026",
            "role": "admin",
        })
        if bootstrap.status_code != 201:
            raise AssertionError(f"Bootstrap failed: {bootstrap.status_code} {bootstrap.text}")
        login = client.post("/api/v1/auth/login", json={
            "email": "benchmark-admin@example.invalid",
            "password": "benchmark-only-password-2026",
        })
        if login.status_code != 200:
            raise AssertionError(f"Login failed: {login.status_code} {login.text}")
        headers = {"Authorization": "Bearer " + login.json()["access_token"]}

        create_latencies = []
        ticket_ids = []
        for row in rows:
            source = "email" if row["channel"] == "email" else "api" if row["channel"] == "api" else "manual"
            started = time.perf_counter()
            response = client.post("/api/v1/tickets", headers=headers, json={
                "subject": row["subject"],
                "description": row["description"],
                "source": source,
            })
            create_latencies.append(time.perf_counter() - started)
            if response.status_code != 201:
                raise AssertionError(f"Ticket create failed: {response.status_code} {response.text}")
            body = response.json()
            if body["human_approval_required"] is not True:
                raise AssertionError("Ticket was created without mandatory human approval.")
            ticket_ids.append(body["ticket_id"])

        list_latencies = []
        listed_ids = []
        for offset in range(0, len(rows), 100):
            started = time.perf_counter()
            response = client.get(
                "/api/v1/tickets",
                headers=headers,
                params={"limit": 100, "offset": offset},
            )
            list_latencies.append(time.perf_counter() - started)
            if response.status_code != 200:
                raise AssertionError(f"Ticket list failed: {response.status_code} {response.text}")
            listed_ids.extend(item["ticket_id"] for item in response.json()["items"])
        if len(listed_ids) != 1000 or set(listed_ids) != set(ticket_ids):
            raise AssertionError("Persisted ticket list does not match all 1,000 created tickets.")

        transition_latencies = []
        for ticket_id in ticket_ids[:100]:
            started = time.perf_counter()
            response = client.patch(
                f"/api/v1/tickets/{ticket_id}/status",
                headers=headers,
                json={"status": "validated", "reason": "Synthetic benchmark transition."},
            )
            transition_latencies.append(time.perf_counter() - started)
            if response.status_code != 200 or response.json()["status"] != "validated":
                raise AssertionError(f"Ticket transition failed: {response.status_code} {response.text}")

        events = client.get(f"/api/v1/tickets/{ticket_ids[0]}/events", headers=headers)
        if events.status_code != 200 or len(events.json()["items"]) != 2:
            raise AssertionError("Ticket lifecycle event history was not persisted correctly.")

        other_bootstrap = client.post("/api/v1/auth/bootstrap", json={
            "bootstrap_token": os.environ["AUTH_BOOTSTRAP_TOKEN"],
            "tenant_id": "synthetic-benchmark-other-tenant",
            "email": "benchmark-other@example.invalid",
            "password": "benchmark-only-password-2026",
            "role": "admin",
        })
        if other_bootstrap.status_code != 201:
            raise AssertionError("Could not create second synthetic tenant.")
        other_login = client.post("/api/v1/auth/login", json={
            "email": "benchmark-other@example.invalid",
            "password": "benchmark-only-password-2026",
        })
        other_headers = {"Authorization": "Bearer " + other_login.json()["access_token"]}
        hidden_ticket = client.get(f"/api/v1/tickets/{ticket_ids[0]}", headers=other_headers)
        hidden_events = client.get(f"/api/v1/tickets/{ticket_ids[0]}/events", headers=other_headers)
        other_list = client.get("/api/v1/tickets", headers=other_headers)
        if hidden_ticket.status_code != 404 or hidden_events.status_code != 404 or other_list.json()["items"]:
            raise AssertionError("Cross-tenant ticket or event isolation failed.")

        return {
            "status": "passed",
            "benchmark_type": "sequential in-process API exercise using temporary SQLite",
            "synthetic_ticket_count": len(rows),
            "created_ticket_count": len(ticket_ids),
            "listed_ticket_count": len(listed_ids),
            "status_transitions_completed": len(transition_latencies),
            "ticket_event_history_check": "passed",
            "cross_tenant_ticket_and_event_isolation": "passed",
            "human_approval_required_for_all_tickets": True,
            "message_delivery_enabled": False,
            "dataset_sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest(),
            "create_latency_ms": {
                "p50": round(statistics.median(create_latencies) * 1000, 3),
                "p95": round(percentile(create_latencies, 0.95) * 1000, 3),
                "mean": round(statistics.mean(create_latencies) * 1000, 3),
                "sequential_requests_per_second": round(len(create_latencies) / sum(create_latencies), 2),
            },
            "list_page_latency_ms": {
                "p50": round(statistics.median(list_latencies) * 1000, 3),
                "p95": round(percentile(list_latencies, 0.95) * 1000, 3),
            },
            "status_transition_latency_ms": {
                "p50": round(statistics.median(transition_latencies) * 1000, 3),
                "p95": round(percentile(transition_latencies, 0.95) * 1000, 3),
            },
            "limitations": [
                "Sequential requests in one process on temporary SQLite; not a production throughput benchmark.",
                "Does not measure LLM answer quality, retrieval accuracy, concurrency, PostgreSQL throughput or external delivery.",
                "Synthetic ticket labels and text are not independently human-adjudicated.",
            ],
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.dataset)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
