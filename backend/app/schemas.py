from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    id: int
    original_name: str
    page_count: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TokenUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class UploadResponse(BaseModel):
    document: DocumentOut
    parent_chunks: int
    child_chunks: int
    ingestion_tokens: int


class QueryRequest(BaseModel):
    question: str
    top_k: Optional[int] = None
    document_ids: Optional[List[int]] = None


class RetrievedContext(BaseModel):
    document_id: int
    parent_chunk_id: str
    score: float
    content: str
    page_range: str


class QueryResponse(BaseModel):
    answer: str
    contexts: List[RetrievedContext]
    token_usage: Optional[TokenUsage]
    log_id: Optional[int]


class LogEntry(BaseModel):
    id: int
    question: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    answer_preview: str
    document_ids: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
