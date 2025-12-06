from typing import List, Tuple


def split_with_overlap(text: str, chunk_size: int, overlap: int) -> List[Tuple[int, int, str]]:
    """
    Split text into chunks with overlap. Returns list of (start_idx, end_idx, chunk_text).
    """
    chunks: List[Tuple[int, int, str]] = []
    start = 0
    text_length = len(text)
    while start < text_length:
        end = min(start + chunk_size, text_length)
        chunk = text[start:end]
        chunks.append((start, end, chunk))
        if end == text_length:
            break
        start = end - overlap
    return chunks
