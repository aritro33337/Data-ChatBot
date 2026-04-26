"""Backend configuration loaded from environment variables."""

from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings — all secrets loaded from .env file."""

    AI_API_KEY: str = Field(..., description="Groq API key")
    SUPABASE_URL: str = Field(..., description="Supabase project URL")
    SUPABASE_KEY: str = Field(..., description="Supabase secret/service key")

    # CORS — safe defaults, no wildcard
    ALLOWED_ORIGINS: list[str] = Field(
        default=["http://localhost:3000", "http://127.0.0.1:3000"],
        description="Allowed CORS origins",
    )

    # Rate limiting (strict on AI endpoint)
    QUERY_RATE_LIMIT: str = Field(
        default="5/minute",
        description="Rate limit for the AI query endpoint",
    )
    HEALTH_RATE_LIMIT: str = Field(
        default="30/minute",
        description="Rate limit for the health endpoint",
    )

    # Query execution limits
    QUERY_TIMEOUT: float = Field(
        default=5.0,
        description="Maximum seconds for a database query",
    )
    MAX_RESPONSE_ROWS: int = Field(
        default=100,
        description="Maximum rows returned per query",
    )

    # AI model
    AI_MODEL: str = Field(
        default="llama-3.3-70b-versatile",
        description="Groq model identifier",
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


@lru_cache()
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
