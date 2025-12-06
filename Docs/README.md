# RAG Parent → Child Retrieval

This project demonstrates a “small-to-big” RAG setup with FastAPI and a React UI. PDFs are split into small _child_ chunks for precise retrieval, but answers are generated using the larger _parent_ chunks to preserve surrounding context and reduce hallucinations.

## What's here
- **backend/** FastAPI app with SQLite + FTS5, PDF ingestion, retrieval, and Q&A endpoints.
- **frontend/** React (Vite) chat-style UI for uploads and questions.
- **data/** Local SQLite DB and uploaded PDFs.
- **Docs/** Implementation notes to help reuse components.
- **run_all.sh**, **backend.sh**, **frontend.sh** helpers to start everything locally.

## Quickstart
1) Install backend deps and run the API
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

2) Start the frontend
```bash
cd frontend
npm install
npm run dev
```

3) Open the UI (default `http://localhost:5173`), upload a PDF, and ask questions.

Optional: set `OPENAI_API_KEY` to let the backend craft answers with OpenAI; otherwise it returns extractive context passages.

Token tracking: uploads return how many tokens were indexed (child chunks), and query responses include prompt/completion token counts.

## How parent retrieval works
1. Ingestion splits PDFs into overlapping parent chunks (defaults: 4k chars) and smaller child chunks (800 chars).
2. Child chunks are indexed with SQLite FTS5 for fast lexical search.
3. At query time, the system searches child chunks, but returns the **parent** text to the LLM/response so the model gets full context.
