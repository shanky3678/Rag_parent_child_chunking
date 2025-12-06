from typing import List

import tiktoken
from langchain.text_splitter import RecursiveCharacterTextSplitter


def _token_len(text: str) -> int:
    enc = tiktoken.get_encoding("cl100k_base")
    return len(enc.encode(text))


def parent_splitter(chunk_size: int = 1500) -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=0,
        separators=["\n\n", "\n", ". "],
        length_function=_token_len,
    )


def child_splitter(chunk_size: int = 200, chunk_overlap: int = 30) -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". "],
        length_function=_token_len,
    )
