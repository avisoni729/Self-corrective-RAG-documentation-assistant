from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from app.graph.state import GraphState
from app.services.llm import get_llm


class GroundednessResult(BaseModel):
    binary_score: str = Field(description="Groundedness score: 'yes' or 'no'")
    reason: str = Field(description="Brief explanation of the decision")


def check_groundedness(state: GraphState) -> dict:
    llm = get_llm()
    structured_llm = llm.with_structured_output(GroundednessResult)
    documents = state.get("relevant_documents", [])
    context = "\n\n".join(
        f"Source: {doc.metadata.get('source', 'unknown')}\n{doc.page_content[:2000]}"
        for doc in documents
    )

    prompt = [
        SystemMessage(
            content=(
                "Verify whether the generated answer is fully supported by the retrieved context. "
                "Mark binary_score as 'yes' only if every factual claim in the answer appears in the context. "
                "If the answer adds unsupported details, mark 'no'."
            )
        ),
        HumanMessage(
            content=(
                f"Question: {state['question']}\n\n"
                f"Context:\n{context}\n\n"
                f"Generated answer:\n{state.get('generation', '')}"
            )
        ),
    ]

    result: GroundednessResult = structured_llm.invoke(prompt)
    is_grounded = result.binary_score.strip().lower() == "yes"
    return {
        "is_grounded": is_grounded,
        "groundedness_failed": not is_grounded,
    }
