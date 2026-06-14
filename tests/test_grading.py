"""Test batched document grading with a mocked LLM (no network)."""

from langchain_core.documents import Document

import app.graph.nodes.grading as grading
from app.graph.nodes.grading import DocumentGrade, GradingResult, grade_documents


class _FakeStructuredLLM:
    def __init__(self, result):
        self._result = result

    def invoke(self, _prompt):
        return self._result


class _FakeLLM:
    def __init__(self, result):
        self._result = result

    def with_structured_output(self, _schema):
        return _FakeStructuredLLM(self._result)


def _docs(n):
    return [Document(page_content=f"doc {i}", metadata={"source": f"{i}.md"}) for i in range(n)]


def test_grading_keeps_only_relevant_documents(monkeypatch):
    result = GradingResult(
        grades=[
            DocumentGrade(index=1, relevant=True),
            DocumentGrade(index=2, relevant=False),
            DocumentGrade(index=3, relevant=True),
        ]
    )
    monkeypatch.setattr(grading, "get_llm", lambda *a, **k: _FakeLLM(result))

    out = grade_documents({"question": "q", "documents": _docs(3)})

    assert len(out["relevant_documents"]) == 2
    assert out["grading_failed"] is False
    assert {d.metadata["source"] for d in out["relevant_documents"]} == {"0.md", "2.md"}


def test_grading_failed_when_nothing_relevant(monkeypatch):
    result = GradingResult(grades=[DocumentGrade(index=1, relevant=False)])
    monkeypatch.setattr(grading, "get_llm", lambda *a, **k: _FakeLLM(result))

    out = grade_documents({"question": "q", "documents": _docs(1)})

    assert out["relevant_documents"] == []
    assert out["grading_failed"] is True


def test_grading_handles_empty_retrieval_without_calling_llm():
    # No documents -> short-circuits, get_llm is never invoked.
    out = grade_documents({"question": "q", "documents": []})
    assert out == {"relevant_documents": [], "grading_failed": True}
