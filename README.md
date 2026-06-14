# RAG Technical Documentation Assistant

A self-corrective Retrieval-Augmented Generation (RAG) system built with **LangGraph** and **FastAPI**. It answers questions over a small corpus of technical documentation using query rewriting, vector retrieval, LLM-based document grading, answer generation with citations, and a groundedness check.

## Features

- LangGraph workflow with explicit nodes and conditional routing
- Self-corrective retry loop when retrieval or groundedness fails
- Document ingestion from local files or URLs
- Session-based conversation memory for follow-up questions
- Feedback endpoint for thumbs up/down ratings
- Semantic embeddings via the Google API (`gemini-embedding-001`) — no model downloads
- Batched document grading (one LLM call per query, not one per chunk) to stay within free-tier limits

## Architecture

```mermaid
flowchart TD
    UserQuery[UserQuery] --> QueryAnalysis
    QueryAnalysis --> Retrieval
    Retrieval --> DocGrading
    DocGrading -->|"relevant docs found"| Generation
    DocGrading -->|"no relevant + retries left"| QueryAnalysis
    DocGrading -->|"max retries exceeded"| FallbackIDK[FallbackIDK]
    Generation --> HallucinationCheck
    HallucinationCheck -->|"grounded"| EndNode[ReturnAnswer]
    HallucinationCheck -->|"not grounded + retries left"| QueryAnalysis
    HallucinationCheck -->|"not grounded + max retries"| FallbackIDK
    FallbackIDK --> EndNode
```

### LangGraph State

The graph shares a typed state object containing:

- `question`, `rewritten_query`, `query_type`
- `documents`, `relevant_documents`
- `generation`, `citations`
- `is_grounded`, `retry_count`, `fallback`
- `messages` for session memory

### Workflow Nodes

| Node | Purpose |
|------|---------|
| Query Analysis | Rewrites the query and classifies query type |
| Retrieval | ChromaDB similarity search (top-k) |
| Document Grading | LLM grades each chunk as relevant/irrelevant |
| Generation | Produces a grounded answer with citations |
| Groundedness Check | Verifies the answer is supported by context |
| Fallback | Returns an honest "I don't know" response |

## Corpus

Bundled docs in [`data/corpus/`](data/corpus/):

- FastAPI First Steps
- LangGraph Quickstart
- Pydantic Models
- ChromaDB Getting Started

Refresh from upstream URLs:

```bash
python scripts/fetch_corpus.py
```

## Setup

### 1. Create virtual environment

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
copy .env.example .env
```

Set your Google API key in `.env` (get one at https://aistudio.google.com/app/apikey):

```env
GOOGLE_API_KEY=your_key_here
```

> **Free-tier note:** the default model is `gemini-2.5-flash-lite`, which has a far larger
> free daily quota than `gemini-2.5-flash` (20 requests/day). Each `/query` makes ~4 LLM
> calls, so a low-quota model is exhausted quickly.
>
> **TLS note:** if a local antivirus/proxy inspects HTTPS and you see
> `CERTIFICATE_VERIFY_FAILED`, set `SSL_VERIFY=false` in `.env`. Leave it `true` otherwise.

### 4. Ingest the corpus

```bash
python scripts/ingest_corpus.py
```

### 5. Run the API

```bash
uvicorn app.main:app --reload
```

Open Swagger UI at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## API Endpoints

### POST `/query`

Submit a question and receive an answer with citations.

**Request**

```json
{
  "question": "How do I create a minimal FastAPI application?",
  "session_id": "optional-session-id"
}
```

**Response**

```json
{
  "query_id": "uuid",
  "session_id": "uuid",
  "answer": "...",
  "citations": [
    {
      "source": "fastapi_first_steps.md",
      "title": "FastAPI First Steps",
      "excerpt": "..."
    }
  ],
  "sources": ["fastapi_first_steps.md"],
  "grounded": true,
  "query_type": "how_to",
  "retry_count": 0,
  "fallback": false
}
```

**Example**

```bash
curl -X POST http://127.0.0.1:8000/query ^
  -H "Content-Type: application/json" ^
  -d "{\"question\": \"What is LangGraph used for?\"}"
```

### POST `/ingest`

Upload one or more `.md`, `.txt`, or `.html` files.

```bash
curl -X POST http://127.0.0.1:8000/ingest ^
  -F "files=@data/corpus/fastapi_first_steps.md"
```

### POST `/ingest/urls`

Ingest documents from URLs.

```bash
curl -X POST http://127.0.0.1:8000/ingest/urls ^
  -H "Content-Type: application/json" ^
  -d "{\"urls\": [\"https://fastapi.tiangolo.com/tutorial/first-steps/\"]}"
```

### GET `/documents`

List indexed sources and chunk counts.

```bash
curl http://127.0.0.1:8000/documents
```

### POST `/feedback`

Submit thumbs up/down feedback.

```bash
curl -X POST http://127.0.0.1:8000/feedback ^
  -H "Content-Type: application/json" ^
  -d "{\"session_id\": \"abc\", \"query_id\": \"xyz\", \"rating\": \"up\", \"comment\": \"Helpful answer\"}"
```

## Testing

```bash
pytest
```

Tests cover the self-corrective routing logic, chunking, offline embeddings, batched
grading (with a mocked LLM), and request validation — no API key or network required.

## Troubleshooting

- **`CERTIFICATE_VERIFY_FAILED`** — a local antivirus/proxy is inspecting HTTPS. Set
  `SSL_VERIFY=false` in `.env` while developing. Leave it `true` otherwise.
- **`429 RESOURCE_EXHAUSTED`** — Gemini free-tier quota hit. The default
  `gemini-2.5-flash-lite` has a generous daily limit; avoid `gemini-2.5-flash` (20/day).
- **Antivirus killing `python`/`uvicorn`** — add the project folder and `.venv` to your
  AV exclusions. A helper script is provided: `scripts/setup_antivirus_exclusions.ps1`.

## Design Decisions

### Gemini for reasoning and embeddings

`gemini-2.5-flash-lite` handles query rewriting, grading, generation, and the groundedness
check — fast, cheap, and with a large free-tier quota. Embeddings use Google's
`gemini-embedding-001` over the same API, which gives real semantic retrieval with **no
local model download** (sidestepping the SSL/antivirus issues that block `sentence-transformers`
or ONNX downloads).

Two offline fallbacks remain available via `EMBEDDING_BACKEND`: `offline` (deterministic hash
embeddings, keyword-level quality, fully air-gapped) and `onnx`/`auto` (Chroma's bundled MiniLM,
one-time download).

### Batched document grading

Rather than one LLM call per retrieved chunk, the grading node sends all `top_k` chunks in a
single structured-output call that returns a relevance verdict per chunk. This cuts a typical
`/query` from ~7 LLM calls to ~4 — meaningfully cheaper and friendlier to free-tier rate limits.

### Chunking strategy

- **Markdown header splitting** first (`#`, `##`, `###`) to preserve section boundaries
- **RecursiveCharacterTextSplitter** with `chunk_size=1000`, `overlap=200`
- Separators prioritize headers and code blocks

Technical docs mix prose and code. A 1000-character chunk keeps most code examples intact while 200-character overlap preserves context across chunk boundaries.

### Retry policy

`MAX_RETRIES=2`. When grading finds no relevant documents or groundedness fails, the graph increments `retry_count`, rewrites the query with stronger instructions, and re-retrieves. After the retry limit, it returns a fallback response instead of hallucinating.

### Session memory

Sessions are stored in an in-memory dict keyed by `session_id`. The last N turns are injected into graph state so follow-up questions retain context. This resets on server restart.

### Feedback storage

Feedback is appended to `data/feedback.jsonl` as simple JSON lines — no database required for the assignment scope.

## Tradeoffs and Future Improvements

- Replace in-memory sessions with Redis or LangGraph checkpointing
- Add hybrid retrieval (BM25 + vector search)
- Add web search fallback when the corpus has no relevant results
- Add a Streamlit/Gradio UI
- Cache embeddings and graded documents for repeated queries
- Add automated evaluation against a golden Q&A set

## Assumptions

- A valid `GOOGLE_API_KEY` is available locally
- Ingestion must run before `/query` can succeed
- Single-process local deployment is sufficient
- The bundled corpus is enough to demonstrate self-corrective RAG behavior

## Project Structure

```
app/
  api/routes.py          # FastAPI endpoints
  graph/                 # LangGraph state, nodes, workflow
  ingestion/             # Load, chunk, index pipeline
  services/              # LLM, embeddings, vector store, sessions
  main.py
data/corpus/             # Documentation corpus
scripts/                 # Fetch + ingest helpers
tests/                   # Pytest suite (routing, ingestion, grading, schemas)
chroma_db/               # Persistent vector store (created at runtime)
```

## License

MIT — created for the Express Analytics intern take-home assignment.
