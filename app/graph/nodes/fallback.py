from app.graph.state import GraphState


def fallback_response(state: GraphState) -> dict:
    message = (
        "I couldn't find enough relevant information in the indexed documentation to answer "
        "your question confidently. Try rephrasing with more specific terms, product names, "
        "or API identifiers."
    )
    return {
        "generation": message,
        "citations": [],
        "is_grounded": True,
        "fallback": True,
    }
