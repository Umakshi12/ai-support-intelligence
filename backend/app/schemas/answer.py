from typing import Literal

from pydantic import BaseModel, Field


class AnswerDraftRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    strategy: Literal["semantic", "lexical", "hybrid"] = "hybrid"


class AnswerCitation(BaseModel):
    chunk_id: str
    source_id: str
    source_name: str
    chunk_index: int
    char_start: int
    char_end: int


class AnswerDraftResponse(BaseModel):
    draft_id: str | None = None
    tenant_id: str
    query: str
    answer: str
    evidence_status: Literal["supported", "insufficient"]
    citations: list[AnswerCitation] = Field(default_factory=list)
    evidence_snapshot: list[dict] = Field(default_factory=list)
    escalation_required: bool
    escalation_reason: str | None = None
    review_status: Literal["pending_review"] = "pending_review"
    send_allowed: Literal[False] = False
    retrieval_strategy: str
    retrieved_chunk_count: int
    generation_provider: str
    generation_model: str
