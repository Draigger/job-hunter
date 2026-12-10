"""Runtime settings, read from environment variables or a local .env file."""

from __future__ import annotations

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    tavily_api_key: SecretStr | None = None
    output_dir: Path = Path("job-results")
    search_depth: str = "advanced"
    results_per_query: int = 10


def get_settings() -> Settings:
    return Settings()
