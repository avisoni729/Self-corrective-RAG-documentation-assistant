from typing import Annotated, Literal

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = None


class Citation(BaseModel):
    source: str
    title: str | None = None
    excerpt: str | None = None


class QueryResponse(BaseModel):
    query_id: str
    session_id: str
    answer: str
    citations: list[Citation]
    sources: list[str]
    grounded: bool
    query_type: str | None = None
    retry_count: int = 0
    fallback: bool = False


class IngestUrlRequest(BaseModel):
    urls: list[str] = Field(..., min_length=1)


class IngestResponse(BaseModel):
    documents_added: int
    chunks_created: int
    sources: list[str]


class DocumentInfo(BaseModel):
    source: str
    title: str | None = None
    chunk_count: int


class DocumentsResponse(BaseModel):
    total_chunks: int
    documents: list[DocumentInfo]


class FeedbackRequest(BaseModel):
    session_id: str
    query_id: str
    rating: Literal["up", "down"]
    comment: str | None = None


class FeedbackResponse(BaseModel):
    status: str = "recorded"


class ErrorResponse(BaseModel):
    detail: str
