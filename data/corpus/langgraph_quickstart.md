# LangGraph Quickstart

Source: https://langchain-ai.github.io/langgraph/tutorials/introduction/

## What is LangGraph

LangGraph is a library for building stateful, multi-step LLM workflows as graphs. It extends LangChain with explicit nodes, edges, and shared state. LangGraph is useful for agentic RAG, tool-using agents, and self-corrective pipelines.

## Core Concepts

A LangGraph workflow is built from:

- **State**: a typed dictionary that flows between nodes
- **Nodes**: functions that read and update state
- **Edges**: connections that define execution order
- **Conditional edges**: routing functions that choose the next node dynamically

## Building a StateGraph

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    input: str
    output: str

def node_a(state: State) -> dict:
    return {"output": state["input"].upper()}

graph = StateGraph(State)
graph.add_node("node_a", node_a)
graph.add_edge(START, "node_a")
graph.add_edge("node_a", END)

app = graph.compile()
result = app.invoke({"input": "hello", "output": ""})
```

## Conditional Routing

Conditional edges let a graph retry, fallback, or branch based on intermediate results:

```python
def route(state: State) -> str:
    if state["output"]:
        return "success"
    return "retry"

graph.add_conditional_edges(
    "node_a",
    route,
    {"success": END, "retry": "node_a"},
)
```

This pattern is common in agentic RAG systems that rewrite queries or reject irrelevant retrieved documents.

## Agentic RAG Pattern

A typical self-corrective RAG graph includes:

1. Query analysis / rewriting
2. Vector retrieval
3. Document grading
4. Answer generation
5. Optional groundedness checking

If grading finds no relevant documents, the graph can increment a retry counter and rewrite the query before retrieving again.

## Persistence and Memory

LangGraph supports checkpointing for durable conversation state. For simpler applications, prior chat messages can be stored in application memory and injected into graph state on each request.

## When to Use LangGraph

Use LangGraph when your LLM application needs explicit control flow, retries, branching, or human-in-the-loop steps. For a single prompt-response call, a plain chain may be enough. For retrieval with verification and fallback paths, LangGraph provides clearer structure than nested if-statements.
