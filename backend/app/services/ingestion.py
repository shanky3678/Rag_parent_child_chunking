from pathlib import Path
from typing import Tuple
from uuid import uuid4

from langchain_community.document_loaders import PyPDFLoader
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Document, ParentBlock
from .embeddings import get_embeddings
from .splitters import child_splitter, parent_splitter
from .tokenizer import count_tokens
from .vectorstore import get_vectorstore


def ingest_pdf(
    session: Session, file_path: Path, original_name: str
) -> Tuple[Document, int, int, int]:
    """
    Ingests a PDF using parent→child hierarchy:
    - Parent blocks: ~1000-2000 tokens stored in DB with UUIDs.
    - Child chunks: ~100-200 tokens with overlap, embedded into vector store with parent_id metadata.
    """
    loader = PyPDFLoader(str(file_path))
    pages = loader.load()
    page_count = len(pages)

    document = Document(
        filename=str(file_path),
        original_name=original_name,
        page_count=page_count,
    )
    session.add(document)
    session.flush()

    p_splitter = parent_splitter(settings.parent_chunk_tokens)
    c_splitter = child_splitter(settings.child_chunk_tokens, settings.child_overlap_tokens)
    vectorstore = get_vectorstore()
    _ = get_embeddings()  # ensure embeddings model is cached

    parent_total = 0
    child_total = 0
    token_total = 0

    concatenated = "\n\n".join([p.page_content for p in pages])
    parent_docs = p_splitter.create_documents([concatenated])

    for parent_doc in parent_docs:
        parent_id = f"doc_{uuid4()}"
        parent_text = parent_doc.page_content
        parent_tokens = count_tokens(parent_text)

        session.add(
            ParentBlock(
                id=parent_id,
                document_id=document.id,
                page_start=None,
                page_end=None,
                text=parent_text,
                token_count=parent_tokens,
            )
        )
        parent_total += 1

        child_docs = c_splitter.create_documents([parent_text])
        texts = [d.page_content for d in child_docs]
        metadatas = [
            {"parent_id": parent_id, "document_id": document.id, "child_index": idx}
            for idx, _ in enumerate(child_docs)
        ]
        if texts:
            vectorstore.add_texts(texts=texts, metadatas=metadatas)
            child_total += len(texts)
            token_total += sum(count_tokens(t) for t in texts)

    vectorstore.persist()

    return document, parent_total, child_total, token_total
