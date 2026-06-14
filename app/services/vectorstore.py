from functools import lru_cache

import chromadb
from langchain_chroma import Chroma

from app.config import get_settings
from app.services.embeddings import get_embeddings

COLLECTION_NAME = "tech_docs"


@lru_cache
def get_chroma_client() -> chromadb.PersistentClient:
    settings = get_settings()
    settings.chroma_path.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(settings.chroma_path))


def get_vectorstore() -> Chroma:
    client = get_chroma_client()
    return Chroma(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding_function=get_embeddings(),
    )


def get_collection_count() -> int:
    client = get_chroma_client()
    try:
        collection = client.get_collection(COLLECTION_NAME)
        return collection.count()
    except Exception:
        return 0


def list_indexed_documents() -> list[dict]:
    client = get_chroma_client()
    try:
        collection = client.get_collection(COLLECTION_NAME)
    except Exception:
        return []

    if collection.count() == 0:
        return []

    result = collection.get(include=["metadatas"])
    counts: dict[str, dict] = {}
    for metadata in result.get("metadatas") or []:
        if not metadata:
            continue
        source = metadata.get("source", "unknown")
        if source not in counts:
            counts[source] = {
                "source": source,
                "title": metadata.get("title"),
                "chunk_count": 0,
            }
        counts[source]["chunk_count"] += 1

    return sorted(counts.values(), key=lambda item: item["source"])
