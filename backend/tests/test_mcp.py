import httpx
import pytest

from app.config import Settings
from app.integrations.mcp import LiveKaprukaMCPGateway


@pytest.mark.asyncio
async def test_live_mcp_retries_transient_server_errors() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        status_code = 503 if attempts < 3 else 200
        return httpx.Response(status_code, json={"ok": True}, request=request)

    gateway = LiveKaprukaMCPGateway(
        Settings(_env_file=None, mcp_demo_mode=False, mcp_max_retries=2)
    )
    await gateway.client.aclose()
    gateway.client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    try:
        response = await gateway._post(json={"jsonrpc": "2.0"})
    finally:
        await gateway.aclose()

    assert response.status_code == 200
    assert attempts == 3

