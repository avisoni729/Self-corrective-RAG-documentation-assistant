from langgraph.graph import END, START, StateGraph

from app.config import get_settings
from app.graph.nodes.fallback import fallback_response
from app.graph.nodes.generation import generate_answer
from app.graph.nodes.grading import grade_documents
from app.graph.nodes.groundedness import check_groundedness
from app.graph.nodes.query_analysis import query_analysis
from app.graph.nodes.retrieval import retrieval
from app.graph.state import GraphState


def route_after_grading(state: GraphState) -> str:
    if state.get("relevant_documents"):
        return "generate"
    settings = get_settings()
    if state.get("retry_count", 0) < settings.max_retries:
        return "retry_query"
    return "fallback"


def route_after_groundedness(state: GraphState) -> str:
    if state.get("is_grounded"):
        return "end"
    settings = get_settings()
    if state.get("retry_count", 0) < settings.max_retries:
        return "retry_query"
    return "fallback"


def increment_retry(state: GraphState) -> dict:
    return {"retry_count": state.get("retry_count", 0) + 1}


def build_graph():
    workflow = StateGraph(GraphState)

    workflow.add_node("query_analysis", query_analysis)
    workflow.add_node("retrieval", retrieval)
    workflow.add_node("grade_documents", grade_documents)
    workflow.add_node("generate", generate_answer)
    workflow.add_node("check_groundedness", check_groundedness)
    workflow.add_node("increment_retry", increment_retry)
    workflow.add_node("fallback", fallback_response)

    workflow.add_edge(START, "query_analysis")
    workflow.add_edge("query_analysis", "retrieval")
    workflow.add_edge("retrieval", "grade_documents")
    workflow.add_conditional_edges(
        "grade_documents",
        route_after_grading,
        {
            "generate": "generate",
            "retry_query": "increment_retry",
            "fallback": "fallback",
        },
    )
    workflow.add_edge("increment_retry", "query_analysis")
    workflow.add_edge("generate", "check_groundedness")
    workflow.add_conditional_edges(
        "check_groundedness",
        route_after_groundedness,
        {
            "end": END,
            "retry_query": "increment_retry",
            "fallback": "fallback",
        },
    )
    workflow.add_edge("fallback", END)

    return workflow.compile()


rag_graph = build_graph()
