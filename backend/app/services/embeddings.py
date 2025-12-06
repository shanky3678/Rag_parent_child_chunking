import os
from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import OpenAIEmbeddings


@lru_cache(maxsize=1)
def get_embeddings():
    """
    Prefer OpenAI embeddings if API key is set; otherwise fall back to MiniLM.
    """
    if os.getenv("OPENAI_API_KEY"):
        return OpenAIEmbeddings()
    # lightweight local model
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
