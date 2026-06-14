#!/usr/bin/env python3
"""Quick local demo of ingestion, retrieval, and optional full RAG query."""

import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("ANONYMIZED_TELEMETRY", "false")
os.environ.setdefault("CHROMA_TELEMETRY", "false")

from app.config import get_settings

if not get_settings().ssl_verify:
    import ssl

    ssl._create_default_https_context = ssl._create_unverified_context

from app.ingestion.indexer import ingest_directory
from app.services.vectorstore import get_collection_count, get_vectorstore, list_indexed_documents


def print_header(title: str) -> None:
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


def demo_index() -> None:
    print_header("1) Indexed corpus")
    docs = list_indexed_documents()
    total = get_collection_count()
    print(f"Total chunks: {total}")
    for doc in docs:
        title = doc.get("title") or doc["source"]
        print(f"  - {title} ({doc['chunk_count']} chunks)")


def demo_retrieval(question: str) -> None:
    print_header("2) Retrieval demo")
    print(f"Question: {question}")
    store = get_vectorstore()
    results = store.similarity_search(question, k=3)
    for index, doc in enumerate(results, start=1):
        source = doc.metadata.get("source", "unknown")
        preview = doc.page_content.replace("\n", " ")[:180]
        print(f"\n[{index}] source={source}")
        print(f"    {preview}...")


def demo_full_rag(question: str) -> None:
    settings = get_settings()
    if not settings.google_api_key or settings.google_api_key == "your_key_here":
        print_header("3) Full RAG query (skipped)")
        print("Set GOOGLE_API_KEY in .env to run the LangGraph workflow demo.")
        return

    from app.graph.workflow import rag_graph

    print_header("3) Full LangGraph RAG demo")
    print(f"Question: {question}")
    result = rag_graph.invoke(
        {
            "session_id": "demo-session",
            "messages": [],
            "question": question,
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
    )
    print(f"\nQuery type: {result.get('query_type')}")
    print(f"Retries: {result.get('retry_count', 0)}")
    print(f"Grounded: {result.get('is_grounded')}")
    print(f"Fallback: {result.get('fallback')}")
    print("\nAnswer:")
    print(result.get("generation", ""))
    citations = result.get("citations") or []
    if citations:
        print("\nCitations:")
        for item in citations:
            print(f"  - {item.get('source')}")


def main() -> None:
    question = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "How do I create a minimal FastAPI application?"
    )

    if get_collection_count() == 0:
        print("Vector store is empty. Running ingestion first...")
        settings = get_settings()
        docs, chunks, _ = ingest_directory(settings.corpus_dir)
        print(f"Ingested {docs} documents -> {chunks} chunks")

    demo_index()
    demo_retrieval(question)
    demo_full_rag(question)

    print_header("4) API demo")
    print("Server:  http://127.0.0.1:8000/docs")
    print("Health:  GET  /health")
    print("Corpus:  GET  /documents")
    print("Ask:     POST /query  {\"question\": \"...\"}")


if __name__ == "__main__":
    main()
