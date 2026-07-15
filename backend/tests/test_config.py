import pytest
from pydantic import ValidationError

from app.config import Settings


def test_secret_values_are_masked_in_settings_repr() -> None:
    settings = Settings(
        _env_file=None,
        llm_api_key="not-a-real-key",
        kapruka_mcp_token="not-a-real-token",
    )
    rendered = repr(settings)
    assert "not-a-real-key" not in rendered
    assert "not-a-real-token" not in rendered


def test_production_live_mcp_requires_https() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            mcp_demo_mode=False,
            kapruka_mcp_url="http://mcp.example.test/mcp",
        )


def test_enabled_llm_requires_api_key() -> None:
    with pytest.raises(ValidationError, match="LLM_API_KEY"):
        Settings(_env_file=None, llm_enabled=True)


def test_production_live_mcp_requires_token() -> None:
    with pytest.raises(ValidationError, match="KAPRUKA_MCP_TOKEN"):
        Settings(
            _env_file=None,
            app_env="production",
            mcp_demo_mode=False,
            kapruka_mcp_url="https://mcp.example.test/mcp",
        )
