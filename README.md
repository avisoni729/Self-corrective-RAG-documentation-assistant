# RAG Technical Documentation Assistant

A self-corrective Retrieval-Augmented Generation (RAG) system built with **LangGraph** and **FastAPI**. It answers questions over technical documentation using query rewriting, vector retrieval, LLM-based document grading, answer generation with citations, and a groundedness check.

## Features

- **LangGraph workflow** with explicit nodes and conditional routing
- **Self-corrective retry loop** — reruns query analysis and retrieval when documents are irrelevant or answers aren't grounded
- **Document ingestion** from local files or URLs
- **Session-based conversation memory** for follow-up questions
- **Feedback endpoint** for thumbs up/down ratings
- **Offline-first embeddings** (no model downloads; antivirus/network safe by default)
- **Bonus features**: Hallucination check (groundedness verification), conversation memory, structured feedback

## Architecture

```
User Query
    ↓
Query Analysis (rewrite + classify)
    ↓
Retrieval (ChromaDB similarity search)
    ↓
Document Grading (LLM relevance check)
    ├─→ If relevant: Generation
    │        ↓
    │    Groundedness Check
    │        ├─→ If grounded: Return Answer
    │        └─→ If not grounded + retries left: Retry
    │
    └─→ If irrelevant + retries left: Retry Query
    └─→ If max retries: Fallback ("I don't know")
```

### LangGraph State

The graph maintains a typed state containing:
- `question`, `rewritten_query`, `query_type`
- `documents`, `relevant_documents`
- `generation`, `citations`
- `is_grounded`, `retry_count`, `fallback`
- `messages` (for session memory)

### Workflow Nodes

| Node | Purpose |
|------|---------|
| **Query Analysis** | Rewrites query and classifies type (conceptual, how-to, troubleshooting, API reference) |
| **Retrieval** | ChromaDB similarity search (top-k chunks) |
| **Document Grading** | LLM grades each chunk as relevant/irrelevant |
| **Generation** | Produces grounded answer with citations |
| **Groundedness Check** | Verifies answer is supported by context |
| **Fallback** | Returns honest "I don't know" response |

## Corpus

Bundled technical documentation in [`data/corpus/`](data/corpus/):

- **FastAPI First Steps** — Basic app setup, routing, parameters
- **LangGraph Quickstart** — Graph concepts, nodes, edges
- **Pydantic Models** — Data validation, constraints, error handling
- **ChromaDB Getting Started** — Vector store setup, queries

Optional: Refresh from upstream URLs:

```bash
python scripts/fetch_corpus.py
```

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/rag-documentation-assistant.git
cd rag-documentation-assistant
```

### 2. Create virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

```bash
copy .env.example .env
```

Set your Google API key in `.env`:

```env
GOOGLE_API_KEY=your_key_here
```

Get a free key: https://aistudio.google.com/app/apikey

### 5. Ingest the corpus

```bash
python scripts/ingest_corpus.py
```

Expected output:
```
Ingested 4 documents -> 30 chunks into ChromaDB
```

### 6. Run the API

```bash
.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open **Swagger UI** at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## API Endpoints

### POST `/query`

Submit a question and receive an answer with citations.

**Request:**
```bash
curl -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I create a minimal FastAPI application?", "session_id": "optional-session-id"}'
```

**Response:**
```json
{
  "query_id": "uuid",
  "session_id": "uuid",
  "answer": "To create a minimal FastAPI application, define a Starlette application with route handlers...",
  "citations": [
    {
      "source": "fastapi_first_steps.md",
      "title": "FastAPI First Steps",
      "excerpt": "from fastapi import FastAPI\n\napp = FastAPI()..."
    }
  ],
  "sources": ["fastapi_first_steps.md"],
  "grounded": true,
  "query_type": "how_to",
  "retry_count": 0,
  "fallback": false
}
```

### POST `/ingest`

Upload and ingest markdown, text, or HTML files.

```bash
curl -X POST http://127.0.0.1:8000/ingest \
  -F "files=@data/corpus/fastapi_first_steps.md"
```

### POST `/ingest/urls`

Ingest documents from URLs.

```bash
curl -X POST http://127.0.0.1:8000/ingest/urls \
  -H "Content-Type: application/json" \
  -d '{"urls": ["https://fastapi.tiangolo.com/tutorial/first-steps/"]}'
```

### GET `/documents`

List indexed sources and chunk counts.

```bash
curl http://127.0.0.1:8000/documents
```

**Response:**
```json
{
  "total_chunks": 30,
  "documents": [
    {
      "source": "fastapi_first_steps.md",
      "title": "FastAPI First Steps",
      "chunk_count": 6
    }
  ]
}
```

### POST `/feedback`

Submit thumbs up/down feedback on an answer.

```bash
curl -X POST http://127.0.0.1:8000/feedback \
  -H "Content-Type: application/json" \
  -d '{"session_id": "abc", "query_id": "xyz", "rating": "up", "comment": "Helpful answer"}'
```

### GET `/health`

Health check endpoint.

```bash
curl http://127.0.0.1:8000/health
```

## Design Decisions

### Gemini Flash for LLM Reasoning

Gemini Flash is cost-efficient and fast for:
- Query rewriting and classification
- Document grading (relevance scoring)
- Answer generation
- Groundedness verification

A single `/query` call typically makes 3–4 Gemini API calls. Free tier is sufficient for testing.

### Embedding Backend: Offline Hash

By default, embeddings use **offline-hash-v1** (no model downloads). This prevents:
- Antivirus blocking Python HTTPS traffic
- SSL certificate inspection errors
- Long ingestion waits

To use ONNX embeddings (better quality but requires download):
```env
EMBEDDING_BACKEND=onnx
```

### Chunking Strategy

- **Markdown header splitting** (`#`, `##`, `###`) preserves section boundaries
- **RecursiveCharacterTextSplitter** with `chunk_size=1000`, `overlap=200`
- Separators prioritize headers and code blocks

Technical docs mix prose and code. 1000-char chunks keep most code examples intact; 200-char overlap preserves context across boundaries.

### Retry Policy

`MAX_RETRIES=2`. When grading finds no relevant documents or groundedness fails:
1. Increment `retry_count`
2. Rewrite query with stronger instructions
3. Re-retrieve from vector store
4. After limit exceeded, return fallback response

This prevents hallucination while allowing recovery from poor initial retrievals.

### Session Memory

Sessions stored in-memory, keyed by `session_id`. Last N turns injected into graph state. Follow-up questions retain context. **Note:** Resets on server restart. For production, use Redis or LangGraph checkpointing.

### Feedback Storage

Feedback appended to `data/feedback.jsonl` as JSON lines. Simple, no database required.

## Tradeoffs & Future Improvements

**Current tradeoffs:**
- In-memory sessions reset on restart (vs. persistent Redis)
- Offline embeddings have lower semantic quality (vs. cloud embeddings)
- Single vector search (no hybrid BM25 + semantic)
- No web search fallback when corpus has no results

**Future improvements:**
- Replace in-memory sessions with Redis or LangGraph checkpointing
- Add hybrid retrieval (BM25 + vector)
- Add web search fallback (Tavily, Serper, Exa)
- Add Streamlit/Gradio UI
- Cache embeddings and graded documents
- Automated evaluation against golden Q&A set

## Testing

### Quick demo (local ingestion + retrieval)

```bash
python scripts/demo.py "How does Pydantic validate models?"
```

Shows: corpus stats, retrieval results, full RAG output.

### API integration tests

```bash
pytest tests/ -v
```

18 tests covering ingestion, retrieval, grading, generation, and API endpoints.

## Antivirus Troubleshooting

If Avast or Windows Defender kills your Python process:

### Avast Exceptions

1. **Settings → General → Exceptions** — add folders:
   - `D:\Curser_inst_here\ds_inten`
   - `D:\Curser_inst_here\ds_inten\.venv`
   - `D:\Curser_inst_here\ds_inten\chroma_db`

2. **Behavior Shield → Exclusions** — allow:
   - `.venv\Scripts\python.exe`
   - `.venv\Scripts\uvicorn.exe`

3. **Web Shield** — if you see `CERTIFICATE_VERIFY_FAILED`, temporarily disable **HTTPS scanning** (Avast breaks Python SSL during development)

### Windows Defender Exclusions

Run **PowerShell as Administrator**:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\setup_antivirus_exclusions.ps1
```

Or manually: **Windows Security → Virus & threat protection → Manage settings → Exclusions** → add the same three folders above.

## Project Structure

```
app/
  api/
    routes.py          # FastAPI endpoints
  graph/
    nodes/
      query_analysis.py
      retrieval.py
      grading.py
      generation.py
      groundedness.py
      fallback.py
    state.py           # TypedDict for LangGraph state
    workflow.py        # Graph builder + routing logic
  ingestion/
    loader.py          # Load from files/URLs
    chunker.py         # Text splitting strategy
    indexer.py         # ChromaDB ingestion
  services/
    llm.py             # Gemini API wrapper
    embeddings.py      # Embedding backend (offline/ONNX/cloud)
    vectorstore.py     # ChromaDB client
    session_store.py   # In-memory sessions
    feedback_store.py  # JSON lines feedback
  config.py            # Settings (Pydantic)
  main.py              # FastAPI app + middleware
data/
  corpus/              # 4 markdown documentation files
  feedback.jsonl       # User feedback (created at runtime)
scripts/
  ingest_corpus.py     # Run ingestion
  fetch_corpus.py      # Refresh docs from URLs
  demo.py              # Local demo without API
tests/
  test_ingestion.py    # Chunk, index, retrieval
  test_nodes.py        # Each LangGraph node
  test_api.py          # API endpoints
chroma_db/             # ChromaDB vector store (created at runtime)
.env.example           # Template for environment variables
requirements.txt       # Python dependencies
README.md              # This file
```

## Assumptions

- A valid `GOOGLE_API_KEY` is available locally
- Ingestion must run before `/query` can succeed
- Single-process local deployment is sufficient
- Bundled corpus is enough to demonstrate self-corrective RAG

## License

MIT — created for the Express Analytics intern take-home assignment.

---

**Questions?** Check the comments in the code or review the LangGraph docs: https://langchain-ai.github.io/langgraph/
