from datetime import datetime
from pydantic import BaseModel, Field


class KnowledgeChunk(BaseModel):
    chunk_id: str
    source_id: str
    source_name: str
    source_type: str
    source_sha256: str
    chunk_index: int
    text: str
    char_start: int
    char_end: int


class KnowledgePreviewResponse(BaseModel):
    source_id: str
    source_name: str
    source_type: str
    source_sha256: str
    uploaded_at: datetime
    extracted_characters: int
    chunk_count: int
    chunks: list[KnowledgeChunk] = Field(default_factory=list)
