"""Settings read from the environment, or from .env during development."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Secret, so that printing or logging the settings never reveals the password.
    database_url: SecretStr
    token_ttl_days: int = Field(default=30, gt=0)
    confirmation_ttl_minutes: int = Field(default=5, gt=0)
    # Per minute. Evaluation runs create many users quickly, so that limit is generous.
    eval_token_limit: int = Field(default=120, gt=0)
    login_limit: int = Field(default=10, gt=0)
    # Simulated minutes that pass per real minute once cooking starts.
    simulation_speed: float = Field(default=10, gt=0)
    # Off by default: is_open always blocks orders, open_hours only warns (ROADMAP, D1).
    enforce_open_hours: bool = False
    dataset_dir: Path = Path("dataset/original/twiggy_genie_v1")

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: SecretStr) -> SecretStr:
        """Hosts hand out postgresql:// URLs; SQLAlchemy needs the driver named."""
        url = value.get_secret_value()
        for prefix in ("postgresql://", "postgres://"):
            if url.startswith(prefix):
                return SecretStr("postgresql+psycopg://" + url.removeprefix(prefix))
        if not url.startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL must be a PostgreSQL URL")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
