from typing import Annotated, TypedDict

from langchain_core.documents import Document
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class GraphState(TypedDict):
    session_id: str
    messages: Annotated[list[BaseMessage], add_messages]
    question: str
    rewritten_query: str
    query_type: str
    documents: list[Document]
    relevant_documents: list[Document]
    generation: str
    citations: list[dict]
    is_grounded: bool
    retry_count: int
    fallback: bool
    grading_failed: bool
    groundedness_failed: bool
