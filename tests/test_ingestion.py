"""Tests for chunking and offline embeddings (no network required)."""

from langchain_core.documents import Document

from app.ingestion.chunker import split_documents
from app.services.embeddings import EMBEDDING_DIM, OfflineHashEmbeddings


def test_split_documents_preserves_source_metadata():
    doc = Document(
        page_content="# Title\n\nIntro paragraph.\n\n## Section\n\n" + ("word " * 400),
        metadata={"source": "doc.md", "title": "Title"},
    )
    chunks = split_documents([doc])

    assert len(chunks) >= 1
    assert all(c.metadata.get("source") == "doc.md" for c in chunks)
    # chunk_index is assigned for ordering/debugging.
    assert all("chunk_index" in c.metadata for c in chunks)


def test_offline_embeddings_are_deterministic_and_correct_dim():
    emb = OfflineHashEmbeddings()
    a = emb.embed_query("fastapi routing")
    b = emb.embed_query("fastapi routing")

    assert len(a) == EMBEDDING_DIM
    assert a == b  # deterministic


def test_offline_embeddings_handle_empty_text():
    emb = OfflineHashEmbeddings()
    vec = emb.embed_query("")
    assert len(vec) == EMBEDDING_DIM
    assert all(v == 0.0 for v in vec)
