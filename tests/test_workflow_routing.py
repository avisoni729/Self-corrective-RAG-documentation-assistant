"""Tests for the self-corrective routing logic (no LLM/network required)."""

from langchain_core.documents import Document

from app.graph.workflow import (
    increment_retry,
    route_after_grading,
    route_after_groundedness,
)


def _doc() -> Document:
    return Document(page_content="x", metadata={"source": "a.md"})


def test_route_to_generate_when_relevant_docs_found():
    state = {"relevant_documents": [_doc()], "retry_count": 0}
    assert route_after_grading(state) == "generate"


def test_route_to_retry_when_no_relevant_docs_and_retries_left():
    state = {"relevant_documents": [], "retry_count": 0}
    assert route_after_grading(state) == "retry_query"


def test_route_to_fallback_when_retries_exhausted(monkeypatch):
    # max_retries defaults to 2; retry_count at the limit must fall back.
    state = {"relevant_documents": [], "retry_count": 2}
    assert route_after_grading(state) == "fallback"


def test_groundedness_routes_to_end_when_grounded():
    state = {"is_grounded": True, "retry_count": 0}
    assert route_after_groundedness(state) == "end"


def test_groundedness_routes_to_retry_when_not_grounded():
    state = {"is_grounded": False, "retry_count": 0}
    assert route_after_groundedness(state) == "retry_query"


def test_groundedness_falls_back_after_retry_limit():
    state = {"is_grounded": False, "retry_count": 2}
    assert route_after_groundedness(state) == "fallback"


def test_increment_retry_increases_count():
    assert increment_retry({"retry_count": 1}) == {"retry_count": 2}
    assert increment_retry({}) == {"retry_count": 1}
