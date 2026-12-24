from sqlalchemy import delete

from app.core.database import SessionLocal
from app.models.ticket import SupportTicket


def clear_tickets() -> None:
    """Clear ticket rows for isolated tests; never used by application routes."""
    with SessionLocal() as db:
        db.execute(delete(SupportTicket))
        db.commit()
