from pathlib import Path
from typing import Optional

from langchain_community.vectorstores import Chroma

from .embeddings import get_embeddings


def get_vectorstore(persist_dir: Optional[Path] = None) -> Chroma:
    persist_directory = str(persist_dir or Path("data/chroma"))
    Path(persist_directory).mkdir(parents=True, exist_ok=True)
    return Chroma(
        collection_name="parent_child_chunks",
        embedding_function=get_embeddings(),
        persist_directory=persist_directory,
    )
