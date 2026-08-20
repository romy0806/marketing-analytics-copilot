from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Marketing Analytics Copilot"
    app_env: str = "development"
    database_url: str = "sqlite:///./marketing_copilot.db"
    api_keys: list[str] = Field(default_factory=lambda: ["local-development-key"])
    allowed_origins: list[str] = Field(default_factory=lambda: ["http://localhost:8501"])
    max_upload_mb: int = Field(default=25, ge=1, le=100)
    max_upload_rows: int = Field(default=250_000, ge=1_000, le=1_000_000)
    max_upload_files: int = Field(default=5, ge=1, le=10)
    rate_limit_per_minute: int = Field(default=60, ge=1, le=1000)
    log_level: str = "INFO"
    openai_model: str = "gpt-4.1-mini"
    product_edition: str = "community"
    credential_encryption_key: str | None = None

    @field_validator("api_keys", "allowed_origins", mode="before")
    @classmethod
    def split_csv(cls, value):
        return [part.strip() for part in value.split(",") if part.strip()] if isinstance(value, str) else value

    @field_validator("api_keys")
    @classmethod
    def block_default_in_production(cls, value, info):
        # Cross-field production enforcement also runs during application startup.
        if not value:
            raise ValueError("At least one API key is required")
        return value


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.app_env == "production" and "local-development-key" in settings.api_keys:
        raise RuntimeError("Replace the development API key before production startup")
    return settings
