#!/usr/bin/env python3
"""Create and verify independently stored review-audit chain-head anchors.

The signed manifest must be copied to storage outside the application database
(e.g. versioned/object-locked storage). Keeping it beside the database defeats
the purpose of detecting a privileged database rewrite or tail deletion.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def canonical_json(value: dict[str, Any]) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def signing_key() -> bytes:
    value = os.getenv("AUDIT_ANCHOR_HMAC_KEY", "")
    if len(value.encode("utf-8")) < 32:
        raise RuntimeError("AUDIT_ANCHOR_HMAC_KEY must contain at least 32 bytes.")
    return value.encode("utf-8")


def sign_manifest(payload: dict[str, Any], key: bytes) -> dict[str, Any]:
    return {**payload, "signature": hmac.new(key, canonical_json(payload), hashlib.sha256).hexdigest()}


def verify_manifest(document: dict[str, Any], key: bytes) -> dict[str, Any]:
    signature = document.get("signature")
    payload = {name: value for name, value in document.items() if name != "signature"}
    expected = hmac.new(key, canonical_json(payload), hashlib.sha256).hexdigest()
    if not isinstance(signature, str) or not hmac.compare_digest(signature, expected):
        raise ValueError("Audit anchor signature is invalid.")
    if payload.get("format_version") != 1 or not isinstance(payload.get("anchors"), list):
        raise ValueError("Unsupported or malformed audit anchor manifest.")
    return payload


def _connect():
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError("Install backend requirements (psycopg[binary]) to use database commands.") from exc
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError("DATABASE_URL is required.")
    url = url.replace("postgresql+psycopg://", "postgresql://", 1)
    return psycopg.connect(url)


def read_current_heads(connection) -> list[dict[str, Any]]:
    query = """
        SELECT latest.draft_id, latest.tenant_id, latest.event_hash,
               latest.created_at, totals.event_count
        FROM (
            SELECT draft_id, tenant_id, event_hash, created_at,
                   ROW_NUMBER() OVER (
                       PARTITION BY draft_id ORDER BY created_at DESC, id DESC
                   ) AS position
            FROM review_audit_events
        ) AS latest
        JOIN (
            SELECT draft_id, COUNT(*) AS event_count
            FROM review_audit_events GROUP BY draft_id
        ) AS totals ON totals.draft_id = latest.draft_id
        WHERE latest.position = 1
        ORDER BY latest.draft_id
    """
    with connection.cursor() as cursor:
        cursor.execute(query)
        rows = cursor.fetchall()
    return [
        {
            "draft_id": row[0],
            "tenant_id": row[1],
            "event_hash": row[2],
            "created_at": row[3].astimezone(timezone.utc).isoformat(),
            "event_count": row[4],
        }
        for row in rows
    ]


def verify_database_anchors(connection, anchors: list[dict[str, Any]]) -> list[str]:
    failures: list[str] = []
    with connection.cursor() as cursor:
        for anchor in anchors:
            cursor.execute(
                """SELECT COUNT(*), COALESCE(BOOL_OR(event_hash = %s), FALSE)
                   FROM review_audit_events
                   WHERE draft_id = %s AND tenant_id = %s""",
                (anchor["event_hash"], anchor["draft_id"], anchor["tenant_id"]),
            )
            count, anchor_still_present = cursor.fetchone()
            if count < anchor["event_count"] or not anchor_still_present:
                failures.append(anchor["draft_id"])
    return failures


def write_manifest(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(document, stream, sort_keys=True, indent=2, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        os.chmod(path, 0o600)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def load_manifest(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as stream:
        document = json.load(stream)
    if not isinstance(document, dict):
        raise ValueError("Audit anchor manifest must be a JSON object.")
    return document


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    export_parser = sub.add_parser("export", help="Sign current per-draft chain heads.")
    export_parser.add_argument("--output", required=True, type=Path)
    verify_parser = sub.add_parser("verify", help="Verify signature and compare anchors with the live database.")
    verify_parser.add_argument("--input", required=True, type=Path)
    args = parser.parse_args(argv)

    try:
        key = signing_key()
        if args.command == "export":
            with _connect() as connection:
                anchors = read_current_heads(connection)
            payload = {
                "format_version": 1,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "anchors": anchors,
            }
            write_manifest(args.output, sign_manifest(payload, key))
            print(f"Exported {len(anchors)} audit chain-head anchors to {args.output}.")
            print("Copy this signed file to independent, access-controlled, versioned storage.")
            return 0

        payload = verify_manifest(load_manifest(args.input), key)
        with _connect() as connection:
            failures = verify_database_anchors(connection, payload["anchors"])
        if failures:
            print("Audit anchor mismatch for draft(s): " + ", ".join(failures), file=sys.stderr)
            return 2
        print(f"Verified {len(payload['anchors'])} independently anchored audit chains.")
        return 0
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        print(f"Audit anchor operation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
