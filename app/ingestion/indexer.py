from pathlib import Path

from langchain_core.documents import Document

from app.ingestion.chunker import split_documents
from app.ingestion.loader import load_directory, load_file, load_url
from app.services.vectorstore import get_vectorstore


def index_documents(documents: list[Document]) -> int:
    if not documents:
        return 0

    chunks = split_documents(documents)
    if not chunks:
        return 0

    vectorstore = get_vectorstore()
    vectorstore.add_documents(chunks)
    return len(chunks)


def ingest_directory(directory: Path) -> tuple[int, int, list[str]]:
    documents = load_directory(directory)
    if not documents:
        return 0, 0, []

    chunks_created = index_documents(documents)
    sources = sorted({doc.metadata.get("source", "unknown") for doc in documents})
    return len(documents), chunks_created, sources


def ingest_files(paths: list[Path]) -> tuple[int, int, list[str]]:
    documents = [load_file(path) for path in paths]
    chunks_created = index_documents(documents)
    sources = sorted({doc.metadata.get("source", "unknown") for doc in documents})
    return len(documents), chunks_created, sources


def ingest_urls(urls: list[str]) -> tuple[int, int, list[str]]:
    documents = [load_url(url) for url in urls]
    chunks_created = index_documents(documents)
    sources = sorted({doc.metadata.get("source", "unknown") for doc in documents})
    return len(documents), chunks_created, sources
