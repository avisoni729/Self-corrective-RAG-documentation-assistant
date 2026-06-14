from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.graph.state import GraphState
from app.services.llm import get_llm


class QueryAnalysisResult(BaseModel):
    rewritten_query: str = Field(description="Expanded search query for vector retrieval")
    query_type: str = Field(
        description="One of: conceptual, how_to, troubleshooting, api_reference"
    )


def _format_history(messages: list) -> str:
    if not messages:
        return "No prior conversation."
    lines = []
    for message in messages[-6:]:
        role = "User" if message.type == "human" else "Assistant"
        lines.append(f"{role}: {message.content}")
    return "\n".join(lines)


def query_analysis(state: GraphState) -> dict:
    llm = get_llm(temperature=0.2)
    structured_llm = llm.with_structured_output(QueryAnalysisResult)

    retry_count = state.get("retry_count", 0)
    retry_hint = ""
    if retry_count > 0:
        retry_hint = (
            "\nPrevious retrieval failed to find relevant documents or produced an ungrounded answer. "
            "Rewrite the query with more specific technical terms, synonyms, and likely doc section names."
        )

    prompt = [
        SystemMessage(
            content=(
                "You prepare user questions for retrieval over technical documentation "
                "(FastAPI, LangGraph, Pydantic, ChromaDB). "
                "Rewrite the question to improve semantic search while preserving intent. "
                "Classify the query type as one of: conceptual, how_to, troubleshooting, api_reference."
                f"{retry_hint}"
            )
        ),
        HumanMessage(
            content=(
                f"Conversation history:\n{_format_history(state.get('messages', []))}\n\n"
                f"Original question: {state['question']}"
            )
        ),
    ]

    result: QueryAnalysisResult = structured_llm.invoke(prompt)
    query_type = result.query_type.lower().strip()
    if query_type not in {"conceptual", "how_to", "troubleshooting", "api_reference"}:
        query_type = "conceptual"

    return {
        "rewritten_query": result.rewritten_query.strip(),
        "query_type": query_type,
        "grading_failed": False,
        "groundedness_failed": False,
    }
