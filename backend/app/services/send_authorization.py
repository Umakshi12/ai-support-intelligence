import hashlib

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.identity import UserAccount
from app.models.review import AnswerDraftRecord, ReviewAuditEvent


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def authorize_exact_approved_draft(
    db: Session,
    *,
    tenant_id: str,
    draft_id: str,
    requested_content: str,
) -> dict:
    """
    Authorize only the exact text approved by an active reviewer in this tenant.

    This function does not send or enqueue a message. It is a policy gate for a
    future delivery adapter.
    """
    draft = db.scalar(
        select(AnswerDraftRecord).where(
            AnswerDraftRecord.id == draft_id,
            AnswerDraftRecord.tenant_id == tenant_id,
        )
    )
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found.")

    if draft.review_status != "approved":
        raise HTTPException(status_code=409, detail="Only approved drafts can pass the send authorization gate.")

    if draft.evidence_status != "supported" or draft.escalation_required or not draft.citations:
        raise HTTPException(status_code=409, detail="Draft does not satisfy the evidence policy.")

    if not draft.reviewed_by_user_id or not draft.reviewed_at:
        raise HTTPException(status_code=409, detail="Approval reviewer identity is missing.")

    reviewer = db.scalar(
        select(UserAccount).where(
            UserAccount.id == draft.reviewed_by_user_id,
            UserAccount.tenant_id == tenant_id,
            UserAccount.is_active.is_(True),
            UserAccount.role.in_([ "admin", "reviewer" ]),
        )
    )
    if reviewer is None:
        raise HTTPException(status_code=409, detail="The approving reviewer is no longer active or authorized.")

    current_digest = sha256_text(draft.current_answer)
    if not draft.approved_content_sha256 or not hashlib.compare_digest(
        current_digest, draft.approved_content_sha256
    ):
        raise HTTPException(status_code=409, detail="Current draft content no longer matches the approved content hash.")

    requested_digest = sha256_text(requested_content)
    if not hashlib.compare_digest(requested_digest, current_digest) or requested_content != draft.current_answer:
        raise HTTPException(status_code=409, detail="Requested content differs from the exact approved response.")

    latest_event = db.scalar(
        select(ReviewAuditEvent)
        .where(
            ReviewAuditEvent.draft_id == draft.id,
            ReviewAuditEvent.tenant_id == tenant_id,
        )
        .order_by(ReviewAuditEvent.created_at.desc(), ReviewAuditEvent.id.desc())
        .limit(1)
    )
    if (
        latest_event is None
        or latest_event.event_type != "approved"
        or latest_event.new_status != "approved"
        or latest_event.actor_user_id != reviewer.id
        or latest_event.new_content_sha256 != current_digest
        or latest_event.content_snapshot != draft.current_answer
        or latest_event.event_metadata.get("approved_content_sha256") != current_digest
    ):
        raise HTTPException(status_code=409, detail="A matching approval audit event could not be verified.")

    return {
        "draft_id": draft.id,
        "tenant_id": tenant_id,
        "authorized_reviewer_id": reviewer.id,
        "approved_content_sha256": current_digest,
        "authorized_content": draft.current_answer,
    }
