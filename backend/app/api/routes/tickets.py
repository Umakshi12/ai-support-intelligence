from fastapi import APIRouter, HTTPException, status

from app.schemas.ticket import TicketCreate, TicketRecord, TicketResponse
from app.services.ticket_store import create_ticket, get_ticket

router = APIRouter(prefix="/api/v1/tickets", tags=["tickets"])


@router.post("/validate", response_model=TicketResponse)
def validate_ticket(payload: TicketCreate):
    return TicketRecord(**payload.model_dump(), status="validated")


@router.post("", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def submit_ticket(payload: TicketCreate):
    record = TicketRecord(**payload.model_dump(), status="received")
    return create_ticket(record)


@router.get("/{ticket_id}", response_model=TicketResponse)
def read_ticket(ticket_id: str):
    record = get_ticket(ticket_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return record
