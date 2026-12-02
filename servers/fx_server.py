"""marriott-fx MCP server: currency conversion via a separate FastAPI service (Exercise 7, optional).

Unlike marriott-pms and marriott-loyalty, this server does not call anything in-process.
It wraps a real HTTP call to services/fx_api.py, which must already be running:

    uvicorn services.fx_api:app --port 9000          # start this first, in its own terminal
    python -m servers.fx_server --http               # Streamable HTTP on 127.0.0.1:8766/mcp
"""
from __future__ import annotations
import os, sys
import httpx2 as httpx
from pydantic import BaseModel
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from servers.errors import fail

FX_API_URL = os.environ.get("FX_API_URL", "http://127.0.0.1:9000")
TIMEOUT_S = float(os.environ.get("FX_TIMEOUT_S", "3"))
mcp = MCPServer("marriott-fx", log_level="WARNING",
                instructions="Currency conversion for guest-facing quotes, backed by a separate FX service.")
READ = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=True)


class Conversion(BaseModel):
    amount: float
    from_currency: str
    to_currency: str
    converted_amount: float
    rate: float
    as_of: str


@mcp.tool(annotations=READ)
async def convert_currency(amount: float, from_currency: str, to_currency: str) -> Conversion:
    """Convert an amount between currencies using the live FX service. Raises a retryable
    error if that service cannot be reached; raises a non-retryable error for an unknown
    currency code or a negative amount."""
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_S) as client:
            r = await client.get(f"{FX_API_URL}/convert",
                                  params={"amount": amount, "from_currency": from_currency, "to_currency": to_currency})
    except httpx.ConnectError as e:
        fail("fx_service_unavailable", f"cannot reach the FX service at {FX_API_URL}: {e}",
             retryable=True, retry_after_s=15)
    except httpx.TimeoutException:
        fail("fx_service_timeout", f"FX service did not respond within {TIMEOUT_S}s",
             retryable=True, retry_after_s=5)
    if r.status_code == 404:
        fail("invalid_currency", r.json().get("detail", "unknown currency"), retryable=False)
    if r.status_code == 422:
        fail("invalid_amount", r.json().get("detail", "invalid amount"), retryable=False)
    if r.status_code >= 400:
        fail("fx_service_error", f"FX service returned {r.status_code}", retryable=True, retry_after_s=10)
    return Conversion(**r.json())


@mcp.resource("fx://rates", mime_type="application/json", description="Current exchange-rate snapshot")
async def rates() -> str:
    """Read-only snapshot of today's rates — attach this for context, not for a computed price."""
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_S) as client:
            r = await client.get(f"{FX_API_URL}/rates")
    except (httpx.ConnectError, httpx.TimeoutException) as e:
        raise ValueError(f"FX service unavailable: {e}")
    return r.text


if __name__ == "__main__":
    if "--http" in sys.argv:
        mcp.run(transport="streamable-http", host="127.0.0.1", port=8766)
    else:
        mcp.run()
