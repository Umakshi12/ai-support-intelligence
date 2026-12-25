import hashlib
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_reviewer
from app.models.identity import UserAccount
from app.models.review import AnswerDraftRecord, ReviewAuditEvent
from app.schemas.review import ReviewDecisionRequest, ReviewEditRequest, SendAuthorizationRequest
from app.services.send_authorization import authorize_exact_approved_draft
from app.services.audit_chain import append_review_audit_event, verify_review_audit_chain

router = APIRouter(prefix="/api/v1/reviews", tags=["human review"])


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _draft_or_404(db: Session, tenant_id: str, draft_id: str, lock: bool = False) -> AnswerDraftRecord:
    query = select(AnswerDraftRecord).where(
        AnswerDraftRecord.id == draft_id,
        AnswerDraftRecord.tenant_id == tenant_id,
    )
    if lock:
        query = query.with_for_update()
    draft = db.scalar(query)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found.")
    return draft


def _event(
    db: Session,
    draft: AnswerDraftRecord,
    actor: UserAccount,
    event_type: str,
    previous_status: str | None,
    new_status: str,
    previous_text: str | None,
    new_text: str,
    metadata: dict | None = None,
):
    append_review_audit_event(db, ReviewAuditEvent(
        id=str(uuid.uuid4()),
        tenant_id=draft.tenant_id,
        draft_id=draft.id,
        actor_user_id=actor.id,
        event_type=event_type,
        previous_status=previous_status,
        new_status=new_status,
        previous_content_sha256=_sha256(previous_text) if previous_text is not None else None,
        new_content_sha256=_sha256(new_text),
        content_snapshot=new_text,
        event_metadata=metadata or {},
    ))


@router.get("/drafts")
def list_review_drafts(
    db: Session = Depends(get_db),
    reviewer: UserAccount = Depends(require_reviewer),
):
    rows = db.scalars(
        select(AnswerDraftRecord)
        .where(AnswerDraftRecord.tenant_id == reviewer.tenant_id)
        .order_by(AnswerDraftRecord.created_at.desc())
    ).all()
    return {"items": [{
        "id": row.id,
        "query": row.query,
        "answer": row.current_answer,
        "evidence_status": row.evidence_status,
        "review_status": row.review_status,
        "escalation_required": row.escalation_required,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
        "reviewed_at": row.reviewed_at,
        "approved_content_sha256": row.approved_content_sha256,
    } for row in rows]}


@router.get("/drafts/{draft_id}")
def get_review_draft(
    draft_id: str,
    db: Session = Depends(get_db),
    reviewer: UserAccount = Depends(require_reviewer),
):
    row = _draft_or_404(db, reviewer.tenant_id, draft_id)
    return {
        "id": row.id,
        "tenant_id": row.tenant_id,
        "created_by_user_id": row.created_by_user_id,
        "query": row.query,
        "original_answer": row.original_answer,
        "answer": row.current_answer,
        "evidence_status": row.evidence_status,
        "citations": row.citations,
        "evidence_snapshot": row.evidence_snapshot,
        "retrieval_strategy": row.retrieval_strategy,
        "generation_provider": row.generation_provider,
        "generation_model": row.generation_model,
        "escalation_required": row.escalation_required,
        "escalation_reason": row.escalation_reason,
        "review_status": row.review_status,
        "approved_content_sha256": row.approved_content_sha256,
        "reviewed_by_user_id": row.reviewed_by_user_id,
        "reviewed_at": row.reviewed_at,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


@router.patch("/drafts/{draft_id}")
def edit_review_draft(
    draft_id: str,
    payload: ReviewEditRequest,
    db: Session = Depends(get_db),
    reviewer: UserAccount = Depends(require_reviewer),
):
    draft = _draft_or_404(db, reviewer.tenant_id, draft_id, lock=True)
    if draft.review_status != "pending_review":
        raise HTTPException(status_code=409, detail="Only pending drafts can be edited.")
    previous = draft.current_answer
    draft.current_answer = payload.answer.strip()
    draft.reviewed_by_user_id = None
    draft.reviewed_at = None
    draft.approved_content_sha256 = None
    draft.updated_at = datetime.now(timezone.utc)
    _event(db, draft, reviewer, "edited", "pending_review", "pending_review", previous, draft.current_answer)
    db.commit()
    return {"id": draft.id, "answer": draft.current_answer, "review_status": draft.review_status}


@router.post("/drafts/{draft_id}/approve")
def approve_review_draft(
    draft_id: str,
    payload: ReviewDecisionRequest,
    db: Session = Depends(get_db),
    reviewer: UserAccount = Depends(require_reviewer),
):
    draft = _draft_or_404(db, reviewer.tenant_id, draft_id, lock=True)
    if draft.review_status != "pending_review":
        raise HTTPException(status_code=409, detail="Only pending drafts can be approved.")
    if draft.evidence_status != "supported" or draft.escalation_required or not draft.citations:
        raise HTTPException(status_code=409, detail="Insufficient-evidence drafts cannot be approved.")
    now = datetime.now(timezone.utc)
    digest = _sha256(draft.current_answer)
    draft.review_status = "approved"
    draft.approved_content_sha256 = digest
    draft.reviewed_by_user_id = reviewer.id
    draft.reviewed_at = now
    draft.updated_at = now
    _event(db, draft, reviewer, "approved", "pending_review", "approved", draft.current_answer, draft.current_answer, {
        "approved_content_sha256": digest,
        "reason": payload.reason,
    })
    db.commit()
    return {
        "id": draft.id,
        "review_status": draft.review_status,
        "approved_content_sha256": draft.approved_content_sha256,
        "reviewed_by_user_id": draft.reviewed_by_user_id,
        "reviewed_at": draft.reviewed_at,
        "send_allowed": False,
    }


@router.post("/drafts/{draft_id}/reject")
def reject_review_draft(
    draft_id: str,
    payload: ReviewDecisionRequest,
    db: Session = Depends(get_db),
    reviewer: UserAccount = Depends(require_reviewer),
):
    draft = _draft_or_404(db, reviewer.tenant_id, draft_id, lock=True)
    if draft.review_status != "pending_review":
        raise HTTPException(status_code=409, detail="Only pending drafts can be rejected.")
    now = datetime.now(timezone.utc)
    draft.review_status = "rejected"
    draft.reviewed_by_user_id = reviewer.id
    draft.reviewed_at = now
    draft.updated_at = now
    _event(db, draft, reviewer, "rejected", "pending_review", "rejected", draft.current_answer, draft.current_answer, {
        "reason": payload.reason,
    })
    db.commit()
    return {
        "id": draft.id,
        "review_status": draft.review_status,
        "reviewed_by_user_id": draft.reviewed_by_user_id,
        "reviewed_at": draft.reviewed_at,
        "send_allowed": False,
    }


@router.post("/drafts/{draft_id}/send-authorization")
def authorize_draft_for_send(
    draft_id: str,
    payload: SendAuthorizationRequest,
    db: Session = Depends(get_db),
    reviewer: UserAccount = Depends(require_reviewer),
):
    """Check delivery eligibility for exact approved text; never sends a message."""
    result = authorize_exact_approved_draft(
        db,
        tenant_id=reviewer.tenant_id,
        draft_id=draft_id,
        requested_content=payload.content,
    )
    return {
        "authorized_for_send": True,
        "message_delivery_enabled": False,
        "message_sent": False,
        **result,
    }


@router.get("/drafts/{draft_id}/events")
def list_review_events(
    draft_id: str,
    db: Session = Depends(get_db),
    reviewer: UserAccount = Depends(require_reviewer),
):
    draft = _draft_or_404(db, reviewer.tenant_id, draft_id)
    events = db.scalars(
        select(ReviewAuditEvent)
        .where(
            ReviewAuditEvent.draft_id == draft.id,
            ReviewAuditEvent.tenant_id == reviewer.tenant_id,
        )
        .order_by(ReviewAuditEvent.created_at.asc(), ReviewAuditEvent.id.asc())
    ).all()
    return {"items": [{
        "id": event.id,
        "actor_user_id": event.actor_user_id,
        "event_type": event.event_type,
        "previous_status": event.previous_status,
        "new_status": event.new_status,
        "previous_content_sha256": event.previous_content_sha256,
        "new_content_sha256": event.new_content_sha256,
        "content_snapshot": event.content_snapshot,
        "metadata": event.event_metadata,
        "previous_event_hash": event.previous_event_hash,
        "event_hash": event.event_hash,
        "created_at": event.created_at,
    } for event in events]}


@router.get("/drafts/{draft_id}/events/verify")
def verify_review_events(
    draft_id: str,
    db: Session = Depends(get_db),
    reviewer: UserAccount = Depends(require_reviewer),
):
    """Verify the per-draft audit hash chain and identify the first invalid event."""
    _draft_or_404(db, reviewer.tenant_id, draft_id)
    return verify_review_audit_chain(db, draft_id)
