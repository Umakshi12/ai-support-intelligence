from typing import Literal

from pydantic import BaseModel, Field


class ReviewEditRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=5000)


class ReviewDecisionRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=1000)


class SendAuthorizationRequest(BaseModel):
    content: str = Field(min_length=1, max_length=5000)


class ReviewDraftSummary(BaseModel):
    id: str
    query: str
    answer: str
    evidence_status: Literal["supported", "insufficient"]
    review_status: Literal["pending_review", "approved", "rejected"]
    escalation_required: bool
    created_at: str
    updated_at: str
    reviewed_at: str | None = None
    approved_content_sha256: str | None = None
