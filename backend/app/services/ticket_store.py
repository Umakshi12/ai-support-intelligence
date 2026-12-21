from app.schemas.ticket import TicketRecord

# Local-development store only. Replace with PostgreSQL in a later milestone.
_TICKETS: dict[str, TicketRecord] = {}


def create_ticket(ticket: TicketRecord) -> TicketRecord:
    _TICKETS[ticket.ticket_id] = ticket
    return ticket


def get_ticket(ticket_id: str) -> TicketRecord | None:
    return _TICKETS.get(ticket_id)


def clear_tickets() -> None:
    _TICKETS.clear()
