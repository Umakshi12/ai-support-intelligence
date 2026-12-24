import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.identity import UserAccount
from app.models.ticket import SupportTicket, TicketStatusEvent
from app.schemas.ticket import TicketCreate, TicketRecord, TicketResponse, TicketStatusUpdate, TicketTriageUpdate

router = APIRouter(prefix="/api/v1/tickets", tags=["tickets"])

_ALLOWED_TRANSITIONS = {
    "received": {"validated", "escalated"},
    "validated": {"queued_for_analysis", "escalated"},
    "queued_for_analysis": {"in_review", "escalated"},
    "in_review": {"approved", "rejected", "escalated"},
    "approved": {"resolved", "escalated"},
    "rejected": {"in_review", "escalated"},
    "escalated": {"in_review", "resolved"},
    "resolved": set(),
}


def _response(row: SupportTicket) -> TicketResponse:
    return TicketResponse(
        ticket_id=row.ticket_id,
        subject=row.subject,
        description=row.description,
        source=row.source,
        status=row.status,
        human_approval_required=row.human_approval_required,
        priority=row.priority,
        assignee_user_id=row.assignee_user_id,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _ticket_or_404(db: Session, tenant_id: str, ticket_id: str) -> SupportTicket:
    row = db.scalar(
        select(SupportTicket).where(
            SupportTicket.ticket_id == ticket_id,
            SupportTicket.tenant_id == tenant_id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return row


@router.post("/validate", response_model=TicketResponse)
def validate_ticket(payload: TicketCreate, user: UserAccount = Depends(get_current_user)):
    record = TicketRecord(**payload.model_dump(), status="validated")
    return TicketResponse(**record.model_dump(), updated_at=record.created_at)


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def submit_ticket(
    payload: TicketCreate,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    record = TicketRecord(**payload.model_dump(), status="received")
    row = SupportTicket(
        ticket_id=record.ticket_id,
        tenant_id=user.tenant_id,
        subject=record.subject,
        description=record.description,
        source=record.source,
        status=record.status,
        human_approval_required=True,
        priority=record.priority,
        assignee_user_id=None,
        created_at=record.created_at,
        updated_at=record.created_at,
    )
    db.add(row)
    db.add(TicketStatusEvent(
        event_id=str(uuid.uuid4()),
        tenant_id=user.tenant_id,
        ticket_id=record.ticket_id,
        actor_user_id=user.id,
        event_type="created",
        previous_status=None,
        new_status="received",
        reason=None,
        details_json=None,
        created_at=record.created_at,
    ))
    db.commit()
    return _response(row)


@router.get("", response_model=dict)
def list_tickets(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    ticket_status: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    assignee_user_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    query = select(SupportTicket).where(SupportTicket.tenant_id == user.tenant_id)
    if ticket_status is not None:
        if ticket_status not in _ALLOWED_TRANSITIONS:
            raise HTTPException(status_code=422, detail="Unknown ticket status.")
        query = query.where(SupportTicket.status == ticket_status)
    if priority is not None:
        if priority not in {"low", "normal", "high", "urgent"}:
            raise HTTPException(status_code=422, detail="Unknown ticket priority.")
        query = query.where(SupportTicket.priority == priority)
    if assignee_user_id is not None:
        query = query.where(SupportTicket.assignee_user_id == assignee_user_id)
    rows = db.scalars(
        query.order_by(SupportTicket.created_at.desc(), SupportTicket.ticket_id.desc())
        .offset(offset).limit(limit)
    ).all()
    return {"items": [_response(row).model_dump() for row in rows], "limit": limit, "offset": offset}


@router.get("/assignees", response_model=dict)
def list_ticket_assignees(
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    if user.role not in {"admin", "reviewer"}:
        raise HTTPException(status_code=403, detail="Only admins and reviewers can view assignable members.")
    rows = db.scalars(
        select(UserAccount)
        .where(UserAccount.tenant_id == user.tenant_id, UserAccount.is_active.is_(True))
        .order_by(UserAccount.email.asc())
    ).all()
    return {"items": [{"id": row.id, "email": row.email, "role": row.role} for row in rows]}


@router.get("/{ticket_id}", response_model=TicketResponse)
def read_ticket(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    return _response(_ticket_or_404(db, user.tenant_id, ticket_id))


@router.patch("/{ticket_id}/status", response_model=TicketResponse)
def update_ticket_status(
    ticket_id: str,
    payload: TicketStatusUpdate,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    row = _ticket_or_404(db, user.tenant_id, ticket_id)
    if payload.status == row.status:
        return _response(row)
    if payload.status not in _ALLOWED_TRANSITIONS[row.status]:
        raise HTTPException(
            status_code=409,
            detail=f"Invalid ticket transition: {row.status} -> {payload.status}.",
        )
    previous_status = row.status
    now = datetime.now(timezone.utc)
    row.status = payload.status
    row.updated_at = now
    db.add(TicketStatusEvent(
        event_id=str(uuid.uuid4()),
        tenant_id=user.tenant_id,
        ticket_id=row.ticket_id,
        actor_user_id=user.id,
        event_type="status_changed",
        previous_status=previous_status,
        new_status=payload.status,
        reason=payload.reason,
        details_json=None,
        created_at=now,
    ))
    db.commit()
    return _response(row)


@router.get("/{ticket_id}/events")
def list_ticket_events(
    ticket_id: str,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    _ticket_or_404(db, user.tenant_id, ticket_id)
    events = db.scalars(
        select(TicketStatusEvent)
        .where(
            TicketStatusEvent.ticket_id == ticket_id,
            TicketStatusEvent.tenant_id == user.tenant_id,
        )
        .order_by(TicketStatusEvent.created_at.asc(), TicketStatusEvent.event_id.asc())
    ).all()
    return {"items": [{
        "event_id": event.event_id,
        "ticket_id": event.ticket_id,
        "actor_user_id": event.actor_user_id,
        "event_type": event.event_type,
        "previous_status": event.previous_status,
        "new_status": event.new_status,
        "reason": event.reason,
        "details": event.details_json,
        "created_at": event.created_at,
    } for event in events]}

@router.patch("/{ticket_id}/triage", response_model=TicketResponse)
def update_ticket_triage(
    ticket_id: str,
    payload: TicketTriageUpdate,
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    if user.role not in {"admin", "reviewer"}:
        raise HTTPException(status_code=403, detail="Only admins and reviewers can update ticket triage.")
    supplied = payload.model_fields_set & {"priority", "assignee_user_id"}
    if not supplied:
        raise HTTPException(status_code=422, detail="Provide a priority or assignee change.")

    row = _ticket_or_404(db, user.tenant_id, ticket_id)
    previous = {"priority": row.priority, "assignee_user_id": row.assignee_user_id}

    if "priority" in supplied and payload.priority is not None:
        row.priority = payload.priority
    if "assignee_user_id" in supplied:
        if payload.assignee_user_id is not None:
            assignee = db.scalar(select(UserAccount).where(
                UserAccount.id == payload.assignee_user_id,
                UserAccount.tenant_id == user.tenant_id,
                UserAccount.is_active.is_(True),
            ))
            if assignee is None:
                raise HTTPException(status_code=404, detail="Active assignee not found in this tenant.")
        row.assignee_user_id = payload.assignee_user_id

    current = {"priority": row.priority, "assignee_user_id": row.assignee_user_id}
    if current != previous:
        now = datetime.now(timezone.utc)
        row.updated_at = now
        db.add(TicketStatusEvent(
            event_id=str(uuid.uuid4()), tenant_id=user.tenant_id, ticket_id=row.ticket_id,
            actor_user_id=user.id, event_type="triage_updated",
            previous_status=row.status, new_status=row.status,
            reason=payload.reason, details_json={"before": previous, "after": current},
            created_at=now,
        ))
        db.commit()
    return _response(row)

