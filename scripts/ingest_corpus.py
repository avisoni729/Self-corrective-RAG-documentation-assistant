#!/usr/bin/env python3
"""Ingest bundled corpus from data/corpus/ into ChromaDB."""

import os
import sys
from pathlib import Path

os.environ.setdefault("ANONYMIZED_TELEMETRY", "false")
os.environ.setdefault("CHROMA_TELEMETRY", "false")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import get_settings
from app.ingestion.indexer import ingest_directory


def main() -> None:
    settings = get_settings()
    corpus_dir = settings.corpus_dir
    if not corpus_dir.exists() or not any(corpus_dir.iterdir()):
        print("Corpus directory is empty. Run scripts/fetch_corpus.py first.")
        sys.exit(1)

    documents_added, chunks_created, sources = ingest_directory(corpus_dir)
    print(f"Ingested {documents_added} documents -> {chunks_created} chunks")
    for source in sources:
        print(f"  - {source}")


if __name__ == "__main__":
    main()
