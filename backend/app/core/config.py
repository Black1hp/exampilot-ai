from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ExamPilot AI"
    environment: str = "development"
    backend_cors_origins: str = "http://localhost:5174,http://127.0.0.1:5174"
    database_url: str = "postgresql+psycopg://exampilot:exampilot@localhost:5432/exampilot"
    ai_provider: str = "mock"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    gemini_api_key: str | None = None
    upload_dir: Path = Field(default=Path("./storage/uploads"))
    max_upload_mb: int = 50

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]

    @property
    def allowed_extensions(self) -> set[str]:
        return {".pdf", ".ppt", ".pptx"}


settings = Settings()
