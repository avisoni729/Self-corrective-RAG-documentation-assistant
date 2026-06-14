from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import get_settings
from app.ingestion.indexer import ingest_files, ingest_urls
from app.models.schemas import (
    Citation,
    DocumentsResponse,
    DocumentInfo,
    FeedbackRequest,
    FeedbackResponse,
    IngestResponse,
    IngestUrlRequest,
    QueryRequest,
    QueryResponse,
)
from app.services.feedback_store import save_feedback
from app.services.session_store import session_store
from app.services.vectorstore import get_collection_count, list_indexed_documents

router = APIRouter()

_rag_graph = None


def get_rag_graph():
    global _rag_graph
    if _rag_graph is None:
        from app.graph.workflow import rag_graph

        _rag_graph = rag_graph
    return _rag_graph


@router.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest) -> QueryResponse:
    if get_collection_count() == 0:
        raise HTTPException(
            status_code=503,
            detail="Vector store is empty. Run ingestion first via POST /ingest or scripts/ingest_corpus.py.",
        )

    session_id = request.session_id or str(uuid4())
    query_id = str(uuid4())
    prior_messages = session_store.get_messages(session_id)

    initial_state = {
        "session_id": session_id,
        "messages": prior_messages,
        "question": request.question.strip(),
        "rewritten_query": "",
        "query_type": "conceptual",
        "documents": [],
        "relevant_documents": [],
        "generation": "",
        "citations": [],
        "is_grounded": False,
        "retry_count": 0,
        "fallback": False,
        "grading_failed": False,
        "groundedness_failed": False,
    }

    try:
        result = get_rag_graph().invoke(initial_state)
    except ValueError as exc:
        # Misconfiguration (e.g. missing GOOGLE_API_KEY).
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:
        message = str(exc)
        if "RESOURCE_EXHAUSTED" in message or "429" in message:
            raise HTTPException(
                status_code=429,
                detail="LLM rate limit / quota exceeded. Check your Gemini free-tier limits and retry shortly.",
            ) from exc
        raise HTTPException(
            status_code=500,
            detail="Failed to process query. Check GOOGLE_API_KEY and service logs.",
        ) from exc

    answer = result.get("generation", "")
    session_store.append_turn(session_id, request.question.strip(), answer)

    citations = [Citation(**item) for item in result.get("citations", [])]
    sources = sorted({item.source for item in citations})

    return QueryResponse(
        query_id=query_id,
        session_id=session_id,
        answer=answer,
        citations=citations,
        sources=sources,
        grounded=bool(result.get("is_grounded")),
        query_type=result.get("query_type"),
        retry_count=result.get("retry_count", 0),
        fallback=bool(result.get("fallback")),
    )


@router.post("/ingest", response_model=IngestResponse)
async def ingest_documents(files: list[UploadFile] = File(...)) -> IngestResponse:
    if not files:
        raise HTTPException(status_code=400, detail="At least one file upload is required.")

    settings = get_settings()
    upload_dir = settings.project_root / "data" / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    temp_paths: list[Path] = []
    for upload in files:
        suffix = Path(upload.filename or "document.txt").suffix or ".txt"
        destination = upload_dir / f"{uuid4()}{suffix}"
        content = await upload.read()
        destination.write_bytes(content)
        temp_paths.append(destination)

    doc_count, chunk_count, sources = ingest_files(temp_paths)
    return IngestResponse(
        documents_added=doc_count,
        chunks_created=chunk_count,
        sources=sources,
    )


@router.post("/ingest/urls", response_model=IngestResponse)
async def ingest_from_urls(request: IngestUrlRequest) -> IngestResponse:
    doc_count, chunk_count, sources = ingest_urls(request.urls)
    if doc_count == 0:
        raise HTTPException(status_code=400, detail="No documents were ingested from the provided URLs.")
    return IngestResponse(
        documents_added=doc_count,
        chunks_created=chunk_count,
        sources=sources,
    )


@router.get("/documents", response_model=DocumentsResponse)
async def list_documents() -> DocumentsResponse:
    indexed = list_indexed_documents()
    documents = [
        DocumentInfo(
            source=item["source"],
            title=item.get("title"),
            chunk_count=item["chunk_count"],
        )
        for item in indexed
    ]
    total_chunks = sum(doc.chunk_count for doc in documents)
    return DocumentsResponse(total_chunks=total_chunks, documents=documents)


@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(request: FeedbackRequest) -> FeedbackResponse:
    save_feedback(
        session_id=request.session_id,
        query_id=request.query_id,
        rating=request.rating,
        comment=request.comment,
    )
    return FeedbackResponse()
