from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseSettings):
    """Typed application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Empresa Ticket Service"
    app_version: str = "0.1.0"
    environment: str = Field(default="development")
    ticket_api_tokens: str = ""
    repository_provider: str = Field(
        default="postgres",
        pattern="^(memory|postgres)$",
    )
    database_url: str = ""


config = AppConfig()
