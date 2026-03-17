from __future__ import annotations

from pathlib import Path
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = Field(..., description="Async PostgreSQL connection string")
    redis_url: str = Field(default="redis://localhost:6379")
    github_token: str = Field(..., description="GitHub personal access token")
    gemini_api_key: str = Field(..., description="Google Gemini API key")
    webhook_secret: str = Field(..., description="GitHub webhook HMAC secret")

    severity_threshold: str = Field(
        default="warning",
        description="Minimum severity to post: critical, warning, suggestion",
    )
    ignored_file_patterns: list[str] = Field(
        default=[
            "*.lock",
            "*.min.js",
            "*.min.css",
            "*.map",
            "*.pb.go",
            "*_generated.*",
            "migrations/*",
            "vendor/*",
        ],
    )
    llm_model: str = Field(default="gemini-2.0-flash")
    llm_max_retries: int = Field(default=1)

    github_api_base: str = Field(default="https://api.github.com")
    queue_name: str = Field(default="pr_review_jobs")
    worker_poll_interval: float = Field(default=1.0)

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
