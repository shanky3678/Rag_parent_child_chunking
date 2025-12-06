from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "RAG Parent-Child Retrieval"
    database_url: str = f"sqlite:///{Path(__file__).resolve().parents[1] / 'data' / 'rag.db'}"
    allow_origins: list[str] = ["*"]  # CORS fully open
    parent_chunk_tokens: int = 1500  # target 1000-2000 tokens
    child_chunk_tokens: int = 180  # target 100-200 tokens
    child_overlap_tokens: int = 30  # target 20-50 tokens
    top_k: int = 5

    class Config:
        env_prefix = "RAG_"


settings = Settings()
