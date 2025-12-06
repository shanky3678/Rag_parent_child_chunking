# Backend Notes

## Stack
- FastAPI + Uvicorn
- SQLite with FTS5 for lexical search
- pypdf for text extraction
- Optional OpenAI client (if `OPENAI_API_KEY` is set)

## Data model
- `documents`: metadata + path to uploaded PDF.
- `parent_chunks`: larger spans (4k char default) tied to a document.
- `child_chunks`: smaller spans (800 char default) linked to parent chunks for retrieval.
- `fts_child_chunks`: SQLite FTS5 virtual table indexing child text and chunk IDs.

## Retrieval flow
1. Search `fts_child_chunks` with `MATCH` to get the best child hits.
2. Aggregate per parent and return top-k parents (default 3).
3. Build the answer using the parent passages. If `OPENAI_API_KEY` is available, the backend calls `gpt-4o-mini`; otherwise it returns the stitched context.

## Key modules
- `app/services/ingestion.py`: saves PDFs, splits into parent/child chunks, populates FTS.
- `app/services/qa.py`: runs FTS queries and builds responses.
- `app/services/text_splitter.py`: overlap-aware chunking helper.
- `app/main.py`: FastAPI wiring, CORS, endpoints.
- `app/config.py`: tunable chunk sizes, origins, defaults (override with `RAG_*` env vars).

## API
- `GET /documents` → list ingested docs.
- `POST /upload` (multipart, file) → ingest a PDF; responds with counts of parent/child chunks.
- `POST /query` (JSON: `question`, optional `document_ids`, optional `top_k`) → returns `answer`, the parent contexts supplied, and token usage for the prompt/completion. Each call is logged to `request_logs`.
- `GET /logs` → recent token logs (last 50) for the mini dashboard.

## Local development
- Create virtualenv, install `backend/requirements.txt`.
- Run `uvicorn app.main:app --reload --port 8000`.
- DB file lives at `data/rag.db`; uploads stored under `data/uploads/`.

## Persistence
SQLite schema is created automatically on startup via `init_db()`, including the FTS5 table. No migrations required for this demo.

`request_logs` keeps per-query token accounting; fields include prompt/completion/total tokens, question, answer preview, document scope, and timestamp.
