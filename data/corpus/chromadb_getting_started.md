# ChromaDB Getting Started

Source: https://docs.trychroma.com/docs/overview/getting-started

## What is Chroma

Chroma is an open-source embedding database designed for retrieval workflows. It stores document chunks, their embeddings, and metadata for similarity search.

## Installation

Install Chroma with pip:

```bash
pip install chromadb
```

Chroma can run fully locally, which makes it a good choice for prototypes and take-home projects.

## Creating a Client

```python
import chromadb

client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_or_create_collection("docs")
```

A persistent client writes data to disk so embeddings survive application restarts.

## Adding Documents

Documents can be added with text, optional metadata, and optional custom IDs:

```python
collection.add(
    ids=["doc-1", "doc-2"],
    documents=[
        "FastAPI is a Python web framework.",
        "LangGraph builds stateful LLM workflows.",
    ],
    metadatas=[
        {"source": "fastapi.md"},
        {"source": "langgraph.md"},
    ],
)
```

Chroma can also compute embeddings automatically if an embedding function is configured.

## Similarity Search

Query the collection to retrieve the most relevant chunks:

```python
results = collection.query(
    query_texts=["How do I build a FastAPI app?"],
    n_results=3,
)
```

Results include documents, distances/scores, and metadata that can be passed to an LLM for grounded answer generation.

## Metadata Filtering

Chroma supports filtering by metadata fields, which helps narrow retrieval to a specific source or document type:

```python
collection.query(
    query_texts=["validation"],
    n_results=4,
    where={"source": "pydantic_models.md"},
)
```

## Using Chroma with LangChain

LangChain provides a `Chroma` vector store wrapper that integrates with retrievers and LangGraph nodes. This allows retrieval nodes to call `similarity_search()` and return `Document` objects with page content and metadata.

## Operational Notes

For local development:

- Use a dedicated persist directory such as `./chroma_db`
- Re-ingest documents when chunking strategy changes
- Track source filenames in metadata for citations in generated answers

Chroma is optimized for prototyping rather than large-scale production serving, but it is an excellent fit for RAG demos and assignments.
