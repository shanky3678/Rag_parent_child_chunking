from functools import lru_cache

import tiktoken


@lru_cache(maxsize=1)
def _encoder():
    # cl100k_base is compatible with GPT-4o/3.5-turbo families
    return tiktoken.get_encoding("cl100k_base")


def count_tokens(text: str) -> int:
    """Return token count for text using cl100k_base; fallback to 4 chars per token heuristic."""
    try:
        return len(_encoder().encode(text))
    except Exception:
        return max(1, len(text) // 4)
