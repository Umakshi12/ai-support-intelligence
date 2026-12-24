from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.identity import UserAccount
from app.models.ticket import SupportTicket
from app.schemas.ticket import TicketCreate, TicketRecord, TicketResponse, TicketStatusUpdate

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
        created_at=record.created_at,
        updated_at=record.created_at,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _response(row)


@router.get("", response_model=dict)
def list_tickets(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    ticket_status: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
):
    query = select(SupportTicket).where(SupportTicket.tenant_id == user.tenant_id)
    if ticket_status is not None:
        if ticket_status not in _ALLOWED_TRANSITIONS:
            raise HTTPException(status_code=422, detail="Unknown ticket status.")
        query = query.where(SupportTicket.status == ticket_status)
    rows = db.scalars(
        query.order_by(SupportTicket.created_at.desc(), SupportTicket.ticket_id.desc())
        .offset(offset).limit(limit)
    ).all()
    return {"items": [_response(row).model_dump() for row in rows], "limit": limit, "offset": offset}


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
    row.status = payload.status
    db.commit()
    db.refresh(row)
    return _response(row)
