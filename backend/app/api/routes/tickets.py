from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user
from app.models.identity import UserAccount
from app.schemas.ticket import TicketCreate, TicketRecord, TicketResponse
from app.services.ticket_store import create_ticket, get_ticket

router = APIRouter(prefix="/api/v1/tickets", tags=["tickets"])


@router.post("/validate", response_model=TicketResponse)
def validate_ticket(payload: TicketCreate, user: UserAccount = Depends(get_current_user)):
    return TicketRecord(**payload.model_dump(), status="validated")


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def submit_ticket(payload: TicketCreate, user: UserAccount = Depends(get_current_user)):
    record = TicketRecord(**payload.model_dump(), status="received")
    return create_ticket(user.tenant_id, record)


@router.get("/{ticket_id}", response_model=TicketResponse)
def read_ticket(ticket_id: str, user: UserAccount = Depends(get_current_user)):
    record = get_ticket(user.tenant_id, ticket_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return record
