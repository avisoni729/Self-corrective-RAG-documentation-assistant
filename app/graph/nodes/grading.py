from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.graph.state import GraphState
from app.services.llm import get_llm


class DocumentGrade(BaseModel):
    index: int = Field(description="1-based index of the document being graded")
    relevant: bool = Field(description="True if the document helps answer the question")


class GradingResult(BaseModel):
    grades: list[DocumentGrade] = Field(
        description="One entry per document, in the same order they were provided"
    )


def grade_documents(state: GraphState) -> dict:
    """Grade all retrieved chunks in a single LLM call.

    Batching keeps the workflow within tight free-tier rate limits and is
    cheaper than grading each chunk in a separate request.
    """
    question = state["question"]
    documents = state.get("documents", [])

    if not documents:
        return {"relevant_documents": [], "grading_failed": True}

    llm = get_llm()
    structured_llm = llm.with_structured_output(GradingResult)

    blocks = []
    for index, document in enumerate(documents, start=1):
        source = document.metadata.get("source", "unknown")
        blocks.append(
            f"[{index}] source={source}\n{document.page_content[:2000]}"
        )
    context = "\n\n---\n\n".join(blocks)

    prompt = [
        SystemMessage(
            content=(
                "You grade retrieved documentation chunks for relevance to a user question. "
                "For each numbered document, decide whether it contains information that helps "
                "answer the question. Return one grade per document, preserving the given index."
            )
        ),
        HumanMessage(
            content=f"Question: {question}\n\nDocuments:\n{context}",
        ),
    ]

    result: GradingResult = structured_llm.invoke(prompt)
    relevant_indexes = {grade.index for grade in result.grades if grade.relevant}

    relevant_documents = [
        document
        for index, document in enumerate(documents, start=1)
        if index in relevant_indexes
    ]

    return {
        "relevant_documents": relevant_documents,
        "grading_failed": len(relevant_documents) == 0,
    }
