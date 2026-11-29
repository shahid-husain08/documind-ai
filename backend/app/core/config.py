from functools import lru_cache
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings validated via Pydantic Settings."""

    # Server Settings
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    PORT: int = 8000
    HOST: str = "0.0.0.0"
    APP_NAME: str = "DocuMind AI"
    VERSION: str = "0.3.0"
    API_V1_STR: str = "/api/v1"
    ALLOWED_ORIGINS: Union[List[str], str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ]

    # Database & Atlas Settings
    MONGODB_URI: str = "mongodb://localhost:27017"
    DATABASE_NAME: str = "documind_db"
    ATLAS_VECTOR_INDEX_NAME: str = "vector_index_chunks"

    # Security & JWT
    JWT_SECRET_KEY: str = "change_this_to_a_super_secret_high_entropy_random_string_in_production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    BCRYPT_ROUNDS: int = 12

    # Ollama Settings
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_HOST: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:3b"
    OLLAMA_NUM_CTX: int = 4096
    OLLAMA_NUM_THREADS: int = 4
    OLLAMA_TEMPERATURE: float = 0.1

    # Embedding Settings
    EMBEDDING_MODEL: str = "intfloat/multilingual-e5-small"
    FALLBACK_EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    EMBEDDING_DIMENSIONS: int = 384
    EMBEDDING_BATCH_SIZE: int = 32

    # Storage Settings
    STORAGE_BACKEND: str = "local"
    LOCAL_STORAGE_DIR: str = "backend/storage/uploads"
    MAX_FILE_SIZE_MB: int = 25

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, list):
            return v
        return ["http://localhost:5173", "http://127.0.0.1:5173"]

    @field_validator("OLLAMA_BASE_URL", mode="before")
    @classmethod
    def sync_ollama_url(cls, v: str, info) -> str:
        # Prioritize OLLAMA_BASE_URL, fallback to OLLAMA_HOST if provided
        return v or "http://localhost:11434"


@lru_cache()
def get_settings() -> Settings:
    """Returns a cached singleton instance of application settings."""
    return Settings()
