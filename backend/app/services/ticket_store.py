from app.schemas.ticket import TicketRecord

# Local-development store; tenant is part of the key to prevent cross-tenant reads.
_TICKETS: dict[tuple[str, str], TicketRecord] = {}


def create_ticket(tenant_id: str, ticket: TicketRecord) -> TicketRecord:
    _TICKETS[(tenant_id, ticket.ticket_id)] = ticket
    return ticket


def get_ticket(tenant_id: str, ticket_id: str) -> TicketRecord | None:
    return _TICKETS.get((tenant_id, ticket_id))


def clear_tickets() -> None:
    _TICKETS.clear()
