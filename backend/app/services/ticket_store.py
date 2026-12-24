from sqlalchemy import delete

from app.core.database import SessionLocal
from app.models.ticket import SupportTicket, TicketStatusEvent


def clear_tickets() -> None:
    """Clear ticket rows and dependent events for isolated tests."""
    with SessionLocal() as db:
        db.execute(delete(TicketStatusEvent))
        db.execute(delete(SupportTicket))
        db.commit()
