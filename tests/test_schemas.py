"""Validation tests for the API request/response models."""

import pytest
from pydantic import ValidationError

from app.models.schemas import FeedbackRequest, IngestUrlRequest, QueryRequest


def test_query_request_rejects_empty_question():
    with pytest.raises(ValidationError):
        QueryRequest(question="")


def test_query_request_accepts_optional_session_id():
    req = QueryRequest(question="What is LangGraph?")
    assert req.session_id is None


def test_feedback_request_rejects_invalid_rating():
    with pytest.raises(ValidationError):
        FeedbackRequest(session_id="s", query_id="q", rating="maybe")


def test_feedback_request_accepts_up_and_down():
    assert FeedbackRequest(session_id="s", query_id="q", rating="up").rating == "up"
    assert FeedbackRequest(session_id="s", query_id="q", rating="down").rating == "down"


def test_ingest_url_request_requires_at_least_one_url():
    with pytest.raises(ValidationError):
        IngestUrlRequest(urls=[])
