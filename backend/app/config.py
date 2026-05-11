"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # App
    APP_NAME: str = "QA Copilot"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/qa_copilot"
    DATABASE_ECHO: bool = False

    # Redis (optional - falls back to in-memory cache)
    REDIS_URL: Optional[str] = "redis://localhost:6379/0"
    CACHE_TTL: int = 3600  # seconds

    # Groq AI
    GROQ_API_KEY: str = ""
    GROQ_MODEL_HEAVY: str = "llama3-70b-8192"
    GROQ_MODEL_LIGHT: str = "llama3-8b-8192"
    GROQ_MAX_RETRIES: int = 3
    GROQ_TIMEOUT: int = 30

    # FAISS Vector Store
    VECTOR_STORE_PATH: str = "./data/vector_store"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # Jira (optional)
    JIRA_URL: Optional[str] = None
    JIRA_EMAIL: Optional[str] = None
    JIRA_API_TOKEN: Optional[str] = None

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:3001"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
