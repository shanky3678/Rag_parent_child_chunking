import shutil
import uuid
from pathlib import Path
from typing import List

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .config import settings
from .database import SessionLocal, get_session, init_db
from .models import Document, RequestLog
from .schemas import (
    DocumentOut,
    QueryRequest,
    QueryResponse,
    RetrievedContext,
    LogEntry,
    UploadResponse,
)
from .services.ingestion import ingest_pdf
from .services.qa import build_answer, retrieve_parents

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allow_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@app.on_event("startup")
def on_startup():
    init_db()
    Path("data/uploads").mkdir(parents=True, exist_ok=True)


@app.get("/documents", response_model=List[DocumentOut])
def list_documents(db: Session = Depends(get_db)):
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return docs


@app.get("/logs", response_model=List[LogEntry])
def list_logs(db: Session = Depends(get_db)):
    logs = db.query(RequestLog).order_by(RequestLog.created_at.desc()).limit(50).all()
    return logs


@app.post("/upload", response_model=UploadResponse)
def upload_pdf(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="Only PDF uploads are supported.")

    destination = Path("data/uploads") / f"{uuid.uuid4()}.pdf"
    with destination.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        document, parent_total, child_total, token_total = ingest_pdf(db, destination, file.filename)
    except Exception as exc:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Failed to ingest PDF: {exc}")

    return UploadResponse(
        document=document,
        parent_chunks=parent_total,
        child_chunks=child_total,
        ingestion_tokens=token_total,
    )


@app.post("/query", response_model=QueryResponse)
def query_docs(payload: QueryRequest, db: Session = Depends(get_db)):
    if not payload.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    contexts: List[RetrievedContext] = retrieve_parents(
        db, payload.question, payload.top_k, payload.document_ids
    )
    answer, token_usage = build_answer(payload.question, contexts)

    log = RequestLog(
        question=payload.question,
        prompt_tokens=token_usage.prompt_tokens if token_usage else 0,
        completion_tokens=token_usage.completion_tokens if token_usage else 0,
        total_tokens=token_usage.total_tokens if token_usage else 0,
        answer_preview=answer[:500],
        document_ids=",".join(map(str, payload.document_ids)) if payload.document_ids else None,
    )
    db.add(log)
    db.flush()

    return QueryResponse(answer=answer, contexts=contexts, token_usage=token_usage, log_id=log.id)
