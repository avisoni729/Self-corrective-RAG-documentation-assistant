from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    google_api_key: str = ""
    chroma_persist_dir: str = "./chroma_db"
    max_retries: int = 2
    top_k: int = 4
    gemini_model: str = "gemini-2.5-flash"
    embedding_backend: str = "google"
    embedding_model: str = "models/gemini-embedding-001"
    google_embedding_model: str = "models/gemini-embedding-001"
    chunk_size: int = 1000
    chunk_overlap: int = 200
    session_max_messages: int = 10
    ssl_verify: bool = True

    @property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parent.parent

    @property
    def corpus_dir(self) -> Path:
        return self.project_root / "data" / "corpus"

    @property
    def feedback_file(self) -> Path:
        return self.project_root / "data" / "feedback.jsonl"

    @property
    def chroma_path(self) -> Path:
        path = Path(self.chroma_persist_dir)
        if not path.is_absolute():
            path = self.project_root / path
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
