"""Application configuration loaded from environment / .env file."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    groq_api_key: str = ""
    # The assignment mandated `gemma2-9b-it`, but Groq has since decommissioned
    # it. We default to `llama-3.3-70b-versatile` — the alternative the
    # assignment explicitly names — which is live and supports tool-calling.
    # Override via GROQ_MODEL in .env if Groq re-lists gemma2-9b-it.
    groq_model: str = "llama-3.3-70b-versatile"

    # Defaults to SQLite so the project runs with zero external setup.
    # Swap for a Postgres/MySQL URL in .env for the production-grade stack.
    database_url: str = "sqlite:///./hcp_crm.db"

    frontend_origin: str = "http://localhost:5173"

    @property
    def llm_enabled(self) -> bool:
        return bool(self.groq_api_key and self.groq_api_key != "your_groq_api_key_here")


@lru_cache
def get_settings() -> Settings:
    return Settings()
