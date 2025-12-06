import os
import re
from typing import List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import ParentBlock
from ..schemas import RetrievedContext, TokenUsage
from .tokenizer import count_tokens
from .vectorstore import get_vectorstore


def retrieve_parents(
    session: Session, question: str, top_k: Optional[int], document_ids: Optional[List[int]]
) -> List[RetrievedContext]:
    limit = top_k or settings.top_k
    sanitized_query = re.sub(r"[^\w\s]", " ", question).strip() or question

    vectorstore = get_vectorstore()
    filter_kwargs = {"document_id": {"$in": document_ids}} if document_ids else None
    child_hits = vectorstore.similarity_search_with_score(
        sanitized_query, k=limit * 3, filter=filter_kwargs
    )

    parent_ids: List[str] = []
    scores = {}
    for doc, score in child_hits:
        pid = doc.metadata.get("parent_id")
        if not pid:
            continue
        if pid not in scores:
            parent_ids.append(pid)
            scores[pid] = score
        else:
            scores[pid] = min(scores[pid], score)
        if len(parent_ids) >= limit:
            break

    contexts: List[RetrievedContext] = []
    if parent_ids:
        blocks = (
            session.execute(select(ParentBlock).where(ParentBlock.id.in_(parent_ids)))
            .scalars()
            .all()
        )
        block_map = {b.id: b for b in blocks}
        for pid in parent_ids:
            block = block_map.get(pid)
            if not block:
                continue
            page_range = (
                f"{block.page_start}-{block.page_end}"
                if block.page_start and block.page_end and block.page_start != block.page_end
                else f"{block.page_start or '?'}"
            )
            contexts.append(
                RetrievedContext(
                    document_id=block.document_id,
                    parent_chunk_id=block.id,
                    score=float(scores.get(pid, 0.0)),
                    content=block.text,
                    page_range=page_range,
                )
            )
    return contexts


def build_answer(question: str, contexts: List[RetrievedContext]) -> Tuple[str, TokenUsage]:
    # Prefer OpenAI if available, otherwise return stitched context.
    api_key = os.getenv("OPENAI_API_KEY")
    prompt_tokens = count_tokens(question) + sum(count_tokens(c.content) for c in contexts)
    if api_key:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=api_key)
            context_block = "\n\n".join(
                f"Context {i+1} (pages {c.page_range}):\n{c.content}" for i, c in enumerate(contexts)
            )
            prompt = (
                "You are a helpful assistant answering questions from documents. "
                "Use the provided context. If the answer is unknown, say so.\n\n"
                f"{context_block}\n\nQuestion: {question}\nAnswer:"
            )
            completion = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
            )
            usage = completion.usage
            token_usage = TokenUsage(
                prompt_tokens=usage.prompt_tokens,
                completion_tokens=usage.completion_tokens,
                total_tokens=usage.total_tokens,
            )
            return completion.choices[0].message.content.strip(), token_usage
        except Exception:
            # Fall back to extractive response
            pass

    if not contexts:
        usage = TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=0,
            total_tokens=prompt_tokens,
        )
        return "No relevant context found to answer this question.", usage

    # Simple extractive response for offline usage.
    snippets = [f"(pages {c.page_range}) {c.content}" for c in contexts]
    completion_tokens = count_tokens("\n---\n".join(snippets))
    usage = TokenUsage(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens,
    )
    return "Relevant context:\n" + "\n---\n".join(snippets), usage
