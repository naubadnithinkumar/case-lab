from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "caselab"
    firebase_project_id: str = ""
    cors_origins: str = "http://localhost:5174,http://127.0.0.1:5174,http://localhost:5173"

    llm_provider: str = "fake"
    openai_api_key: str = Field(default="", repr=False)
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"
    llm_timeout_seconds: float = 60.0

    ai_daily_quota: int = 5
    ai_per_minute_limit: int = 3
    ai_max_prompt_chars: int = 1500
    ai_draft_ttl_days: int = 7

    max_case_bytes: int = 6_000_000
    max_cases_per_user: int = 50

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
