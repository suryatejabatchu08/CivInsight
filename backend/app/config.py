from functools import lru_cache
from os import environ
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BACKEND_DIR / "data"


class Settings(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    app_env: Literal["development", "test", "production"] = "development"
    retrieval_mode: Literal["qdrant", "mock"] = "qdrant"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    schemes_data_path: Path = DATA_DIR / "source" / "updated_data.csv"

    qdrant_url: str | None = None
    qdrant_api_key: SecretStr | None = None
    qdrant_collection: str = Field(default="civinsight_dev", min_length=1)
    dense_embedding_model: str = Field(default="BAAI/bge-small-en-v1.5", min_length=1)
    sparse_embedding_model: str = Field(default="Qdrant/bm25", min_length=1)

    groq_api_key: SecretStr | None = None
    groq_model: str = Field(default="openai/gpt-oss-20b", min_length=1)
    llm_input_price_per_million: float | None = Field(default=None, ge=0)
    llm_output_price_per_million: float | None = Field(default=None, ge=0)

    retrieval_top_k: int = Field(default=5, gt=0)
    retrieval_candidate_k: int = Field(default=10, gt=0)
    chunk_target_tokens: int = Field(default=300, gt=0)
    chunk_max_tokens: int = Field(default=450, gt=0)
    chunk_overlap_tokens: int = Field(default=40, ge=0)
    max_context_tokens: int = Field(default=2500, gt=0)
    max_output_tokens: int = Field(default=600, gt=0)

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    enable_jsonl_logging: bool = False

    @model_validator(mode="after")
    def check_limits(self) -> "Settings":
        if self.app_env == "production" and self.retrieval_mode == "mock":
            raise ValueError("Mock retrieval is only available in development and test.")
        if self.retrieval_candidate_k < self.retrieval_top_k:
            raise ValueError("RETRIEVAL_CANDIDATE_K must be at least RETRIEVAL_TOP_K.")
        if not self.chunk_overlap_tokens < self.chunk_target_tokens <= self.chunk_max_tokens:
            raise ValueError("Chunk settings must satisfy overlap < target <= maximum.")
        return self


@lru_cache
def get_settings() -> Settings:
    values = {**dotenv_values(BACKEND_DIR / ".env"), **environ}
    configured = {
        name: values[name.upper()]
        for name in Settings.model_fields
        if values.get(name.upper()) not in ("", None)
    }
    if "schemes_data_path" in configured:
        configured["schemes_data_path"] = BACKEND_DIR / configured["schemes_data_path"]
    return Settings.model_validate(configured)
