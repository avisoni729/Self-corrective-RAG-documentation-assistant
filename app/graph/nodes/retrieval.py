from app.config import get_settings
from app.graph.state import GraphState
from app.services.vectorstore import get_vectorstore


def retrieval(state: GraphState) -> dict:
    settings = get_settings()
    vectorstore = get_vectorstore()
    query = state.get("rewritten_query") or state["question"]
    documents = vectorstore.similarity_search(query, k=settings.top_k)
    return {"documents": documents}
