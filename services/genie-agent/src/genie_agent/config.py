"""Settings read from the environment, or from .env during development."""

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: SecretStr
    commerce_api_url: AnyHttpUrl = AnyHttpUrl("http://127.0.0.1:8000")
    mcp_url: AnyHttpUrl | None = None

    # Without a key the rest of the service still runs, and chat reports itself unavailable.
    gemini_api_key: SecretStr | None = None
    # Another provider, used only when no Gemini model can answer. Optional.
    groq_api_key: SecretStr | None = None
    groq_models: str = "openai/gpt-oss-120b,openai/gpt-oss-20b"
    # Tried in order. Each model has its own free quota, so the second also helps when
    # the first has run out. Comma separated.
    llm_models: str = "gemini-3.5-flash-lite,gemini-3.1-flash-lite"
    llm_first_token_seconds: float = Field(default=12, gt=0)

    chat_messages_per_day: int = Field(default=100, gt=0)
    # Protects the shared AI quota from being drained by one busy day.
    chat_messages_per_day_total: int = Field(default=1000, gt=0)

    @field_validator("gemini_api_key", "groq_api_key")
    @classmethod
    def empty_means_no_key(cls, value: SecretStr | None) -> SecretStr | None:
        return value if value and value.get_secret_value().strip() else None

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: SecretStr) -> SecretStr:
        scheme, _, rest = value.get_secret_value().partition("://")
        if scheme not in {"postgres", "postgresql", "postgresql+psycopg"}:
            raise ValueError("DATABASE_URL must be a PostgreSQL URL")
        return SecretStr(f"postgresql+psycopg://{rest}")

    @property
    def mcp_endpoint(self) -> str:
        return str(self.mcp_url or f"{str(self.commerce_api_url).rstrip('/')}/mcp")

    @property
    def models(self) -> list[str]:
        return _names(self.llm_models)

    @property
    def backup_models(self) -> list[str]:
        return _names(self.groq_models)


def _names(text: str) -> list[str]:
    return [name.strip() for name in text.split(",") if name.strip()]
