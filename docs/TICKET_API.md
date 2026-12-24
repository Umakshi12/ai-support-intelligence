# Ticket API

All endpoints are tenant-scoped and require a valid bearer token. The server derives the tenant from the authenticated user; clients cannot submit a tenant ID.

## Create a ticket

`POST /api/v1/tickets`

```json
{
  "subject": "Unable to access my account",
  "description": "I reset my password but still cannot log in.",
  "source": "manual",
  "priority": "normal"
}
```

Allowed sources: `manual`, `email`, `api`, `csv`. Allowed priorities: `low`, `normal`, `high`, `urgent`. Priority defaults to `normal`. Every ticket has `human_approval_required: true`.

## List and filter tickets

`GET /api/v1/tickets?limit=50&offset=0&status=in_review&priority=urgent&assignee_user_id=<user-id>`

Filters are optional. Pagination limit is 1-100. The tenant is always taken from the bearer token.

## List assignable members

`GET /api/v1/tickets/assignees` returns active members in the authenticated tenant. Only admins and reviewers can call it; it is used to populate the assignment selector without exposing another tenant's users.

## Update triage

`PATCH /api/v1/tickets/{ticket_id}/triage`

Available to tenant admins and reviewers. Assignees must be active members of the same tenant.

```json
{
  "priority": "urgent",
  "assignee_user_id": "00000000-0000-4000-8000-000000000000",
  "reason": "Production outage reported by customer"
}
```

To unassign, explicitly send `"assignee_user_id": null`. Omit a field to leave it unchanged. A successful change writes a `triage_updated` event with actor, timestamp, reason and structured before/after values. A user from another tenant is returned as not found.

## Status and history

- `PATCH /api/v1/tickets/{ticket_id}/status` applies only allowed lifecycle transitions.
- `GET /api/v1/tickets/{ticket_id}/events` returns status and triage events.

Ticket status approval is a workflow state only. It does not send an email, WhatsApp message or any other customer communication. Human approval remains mandatory.

## Database migration

Apply Alembic revision `0007_ticket_triage` after `0006_ticket_events_rls`. Existing tickets receive priority `normal`; assignee is nullable. The migration adds structured event details. PostgreSQL tenant RLS continues to scope both tickets and event history.
