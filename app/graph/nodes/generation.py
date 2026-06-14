from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser

from app.graph.state import GraphState
from app.services.llm import get_llm


def _format_context(documents: list) -> str:
    blocks = []
    for index, document in enumerate(documents, start=1):
        source = document.metadata.get("source", "unknown")
        title = document.metadata.get("title", "")
        header = f"[{index}] source={source}"
        if title:
            header += f", title={title}"
        blocks.append(f"{header}\n{document.page_content}")
    return "\n\n---\n\n".join(blocks)


def _extract_citations(documents: list) -> list[dict]:
    citations = []
    seen = set()
    for document in documents:
        source = document.metadata.get("source", "unknown")
        if source in seen:
            continue
        seen.add(source)
        citations.append(
            {
                "source": source,
                "title": document.metadata.get("title"),
                "excerpt": document.page_content[:240],
            }
        )
    return citations


def generate_answer(state: GraphState) -> dict:
    llm = get_llm(temperature=0.1)
    parser = StrOutputParser()
    documents = state.get("relevant_documents", [])
    context = _format_context(documents)
    query_type = state.get("query_type", "conceptual")

    prompt = [
        SystemMessage(
            content=(
                "You are a technical documentation assistant. "
                "Answer ONLY using the provided context. "
                "If the context is insufficient, say so clearly. "
                "Include inline citations like [source: filename] when referencing facts. "
                f"The query type is: {query_type}."
            )
        ),
        HumanMessage(
            content=(
                f"Question: {state['question']}\n\n"
                f"Context:\n{context}\n\n"
                "Write a clear, accurate answer with citations."
            )
        ),
    ]

    generation = parser.invoke(llm.invoke(prompt))
    citations = _extract_citations(documents)
    return {
        "generation": generation,
        "citations": citations,
    }
