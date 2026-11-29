from functools import lru_cache
from datetime import date
from typing import Literal
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    demo_mode: bool = True
    app_environment: Literal["local", "render"] = "local"
    enable_demo_reset: bool = True
    database_url: SecretStr | None = None
    migration_database_url: SecretStr | None = None
    db_schema: str = Field(default="coveragesignal", pattern=r"^coveragesignal(?:_[a-z0-9_]+)?$")
    demo_reference_date: date = date(2026, 11, 4)
    admin_api_key: SecretStr = SecretStr("")
    typesafe_api_key: SecretStr = SecretStr("")
    openai_api_key: SecretStr = SecretStr("")
    jev_mode: Literal["disabled", "live", "deterministic_mock"] = "disabled"
    openai_mode: Literal["disabled", "live", "deterministic_mock"] = "disabled"
    jev_model: str = "jev-latest"
    openai_model: str = "gpt-4o-mini"
    jev_confidence_threshold: float = Field(default=0.8, ge=0, le=1)
    ai_timeout_seconds: float = Field(default=15, gt=0, le=60)
    max_upload_bytes: int = Field(default=5242880, gt=0, le=5242880)
    max_policy_pages: int = Field(default=20, gt=0, le=50)
    max_policy_characters: int = Field(default=60000, gt=0, le=120000)
    max_policy_sections: int = Field(default=12, gt=0, le=20)
    cors_origins: list[str] = Field(default_factory=lambda: [
        "https://cvrgweb.vercel.app", "http://localhost:3000", "http://127.0.0.1:3000"
    ])


@lru_cache
def get_settings() -> Settings:
    return Settings()
