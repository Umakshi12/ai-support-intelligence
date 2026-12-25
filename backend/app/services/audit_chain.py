"""Hash-chain helpers for review audit events.

The chain makes individual edits/deletions detectable. It is not immutable against
a database superuser who can rewrite every subsequent hash; deployment controls
must restrict database writes and preserve independent backups/anchors.
"""
import hashlib
import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.review import ReviewAuditEvent


def _timestamp(value: datetime | str | None) -> str:
    if value is None:
        value = datetime.now(timezone.utc)
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def audit_event_payload(event: ReviewAuditEvent) -> dict:
    return {
        "id": event.id,
        "tenant_id": event.tenant_id,
        "draft_id": event.draft_id,
        "actor_user_id": event.actor_user_id,
        "event_type": event.event_type,
        "previous_status": event.previous_status,
        "new_status": event.new_status,
        "previous_content_sha256": event.previous_content_sha256,
        "new_content_sha256": event.new_content_sha256,
        "content_snapshot": event.content_snapshot,
        "event_metadata": event.event_metadata or {},
        "created_at": _timestamp(event.created_at),
        "previous_event_hash": event.previous_event_hash,
    }


def calculate_event_hash(event: ReviewAuditEvent) -> str:
    canonical = json.dumps(
        audit_event_payload(event),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def append_review_audit_event(db: Session, event: ReviewAuditEvent) -> None:
    latest = db.scalar(
        select(ReviewAuditEvent)
        .where(ReviewAuditEvent.draft_id == event.draft_id)
        .order_by(ReviewAuditEvent.created_at.desc(), ReviewAuditEvent.id.desc())
        .limit(1)
    )
    if latest is not None and not latest.event_hash:
        raise RuntimeError("Previous review audit event is not hash-chained; apply the audit-chain migration.")
    event.previous_event_hash = latest.event_hash if latest else None
    if event.created_at is None:
        event.created_at = datetime.now(timezone.utc)
    if latest is not None:
        latest_time = latest.created_at
        if latest_time.tzinfo is None:
            latest_time = latest_time.replace(tzinfo=timezone.utc)
        event_time = event.created_at
        if event_time.tzinfo is None:
            event_time = event_time.replace(tzinfo=timezone.utc)
        if event_time <= latest_time:
            event.created_at = latest_time + timedelta(microseconds=1)
    event.event_hash = calculate_event_hash(event)
    db.add(event)


def verify_review_audit_chain(db: Session, draft_id: str) -> dict:
    events = db.scalars(
        select(ReviewAuditEvent)
        .where(ReviewAuditEvent.draft_id == draft_id)
        .order_by(ReviewAuditEvent.created_at.asc(), ReviewAuditEvent.id.asc())
    ).all()
    expected_previous = None
    for event in events:
        if event.previous_event_hash != expected_previous:
            return {
                "valid": False,
                "event_count": len(events),
                "invalid_event_id": event.id,
                "reason": "previous_hash_mismatch",
            }
        if not event.event_hash or calculate_event_hash(event) != event.event_hash:
            return {
                "valid": False,
                "event_count": len(events),
                "invalid_event_id": event.id,
                "reason": "event_hash_mismatch",
            }
        expected_previous = event.event_hash
    return {"valid": True, "event_count": len(events), "invalid_event_id": None, "reason": None}
