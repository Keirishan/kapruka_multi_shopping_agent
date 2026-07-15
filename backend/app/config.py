from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_name: str = "Kapruka AI Shopping Concierge"
    api_prefix: str = "/api/v1"
    log_level: str = "INFO"
    cors_origins: list[str] | str = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    llm_enabled: bool = False
    llm_provider: str = "openai"
    llm_model: str = "gpt-4.1-mini"
    llm_api_key: SecretStr | None = None

    kapruka_mcp_url: AnyHttpUrl = AnyHttpUrl("https://mcp.kapruka.com/mcp")
    kapruka_mcp_token: SecretStr | None = None
    mcp_demo_mode: bool = True
    mcp_timeout_seconds: float = Field(default=12.0, ge=1, le=60)
    mcp_max_retries: int = Field(default=2, ge=0, le=5)
    mcp_product_search_limit: int = Field(default=24, ge=1, le=100)
    mcp_tool_search_products: str = "kapruka_search_products"
    mcp_tool_browse_categories: str = "kapruka_list_categories"
    mcp_tool_delivery_quote: str = "kapruka_check_delivery"
    mcp_tool_guest_checkout: str = "kapruka_create_order"
    mcp_tool_track_order: str = "kapruka_track_order"

    database_url: str = "sqlite+aiosqlite:///./kapruka.db"
    redis_url: str = "redis://localhost:6379/0"
    mcp_cache_enabled: bool = True
    product_cache_ttl_seconds: int = Field(default=120, ge=15, le=3_600)
    rate_limit_per_minute: int = Field(default=60, ge=1, le=10_000)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @model_validator(mode="after")
    def validate_live_integrations(self) -> "Settings":
        if self.llm_enabled and not self.llm_api_key:
            raise ValueError("LLM_API_KEY is required when LLM_ENABLED is true.")
        if (
            self.app_env == "production"
            and not self.mcp_demo_mode
            and self.kapruka_mcp_url.scheme != "https"
        ):
            raise ValueError("Live production MCP endpoints must use HTTPS.")
        if (
            self.app_env == "production"
            and not self.mcp_demo_mode
            and not self.kapruka_mcp_token
        ):
            raise ValueError("KAPRUKA_MCP_TOKEN is required for live production MCP.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
