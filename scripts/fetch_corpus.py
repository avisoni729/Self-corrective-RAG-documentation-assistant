#!/usr/bin/env python3
"""Fetch technical documentation pages into data/corpus/."""

from pathlib import Path

import httpx

from app.ingestion.loader import html_to_text

CORPUS_SOURCES = [
    {
        "filename": "fastapi_first_steps.md",
        "url": "https://fastapi.tiangolo.com/tutorial/first-steps/",
        "title": "FastAPI First Steps",
    },
    {
        "filename": "langgraph_quickstart.md",
        "url": "https://langchain-ai.github.io/langgraph/tutorials/introduction/",
        "title": "LangGraph Quickstart",
    },
    {
        "filename": "pydantic_models.md",
        "url": "https://docs.pydantic.dev/latest/concepts/models/",
        "title": "Pydantic Models",
    },
    {
        "filename": "chromadb_getting_started.md",
        "url": "https://docs.trychroma.com/docs/overview/getting-started",
        "title": "ChromaDB Getting Started",
    },
]


def fetch_corpus(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for source in CORPUS_SOURCES:
        print(f"Fetching {source['url']} ...")
        response = httpx.get(source["url"], timeout=60.0, follow_redirects=True)
        response.raise_for_status()
        text = html_to_text(response.text)
        content = f"# {source['title']}\n\nSource: {source['url']}\n\n{text}\n"
        destination = output_dir / source["filename"]
        destination.write_text(content, encoding="utf-8")
        print(f"  -> wrote {destination}")


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    fetch_corpus(project_root / "data" / "corpus")
