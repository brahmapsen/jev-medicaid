from typing import Literal
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    typesafe_api_key: SecretStr = SecretStr("")
    openai_api_key: SecretStr = SecretStr("")
    jev_mode: Literal["disabled", "live", "deterministic_mock"] = "disabled"
    openai_mode: Literal["disabled", "live", "deterministic_mock"] = "disabled"
    jev_model: str = "jev-latest"
    openai_model: str = "gpt-4o-mini"
    jev_confidence_threshold: float = Field(default=0.8, ge=0, le=1)
    ai_timeout_seconds: float = Field(default=15, gt=0, le=60)
