from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

TicketSource = Literal["manual", "email", "api", "csv"]
TicketPriority = Literal["low", "normal", "high", "urgent"]
TicketStatus = Literal[
    "received", "validated", "queued_for_analysis", "in_review",
    "approved", "rejected", "resolved", "escalated"
]


class TicketCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    subject: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=10, max_length=5000)
    source: TicketSource = "manual"
    priority: TicketPriority = "normal"


class TicketRecord(BaseModel):
    ticket_id: str = Field(default_factory=lambda: f"TKT-{uuid4().hex[:12].upper()}")
    subject: str
    description: str
    source: TicketSource
    status: TicketStatus = "received"
    priority: TicketPriority = "normal"
    assignee_user_id: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    human_approval_required: bool = True


class TicketStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: TicketStatus
    reason: str | None = Field(default=None, max_length=500)


class TicketResponse(BaseModel):
    ticket_id: str
    subject: str
    description: str
    source: TicketSource
    status: TicketStatus
    human_approval_required: bool
    priority: TicketPriority
    assignee_user_id: str | None
    created_at: datetime
    updated_at: datetime


class TicketTriageUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    priority: TicketPriority | None = None
    assignee_user_id: str | None = Field(default=None, min_length=36, max_length=36)
    reason: str | None = Field(default=None, max_length=500)
