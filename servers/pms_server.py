"""marriott-pms MCP server: reservations, extension quotes and (optionally) booking changes.

    python -m servers.pms_server                     # stdio, read-only
    PMS_MODE=write python -m servers.pms_server      # adds modify_booking
    python -m servers.pms_server --http              # Streamable HTTP on 127.0.0.1:8765/mcp
"""
from __future__ import annotations
import json, os, sys, uuid
from datetime import datetime, timezone
from pathlib import Path
from pydantic import BaseModel
from mcp.server.mcpserver import MCPServer, Context
from mcp.types import ToolAnnotations
from backend import data, upstream
from servers.errors import fail
from servers.resilience import Breaker, guarded, UpstreamTimeout, CircuitOpen

ROOT = Path(__file__).resolve().parents[1]
MODE = os.environ.get("PMS_MODE", "read")
TIMEOUT_S = float(os.environ.get("PMS_UPSTREAM_TIMEOUT_S", "2"))
mcp = MCPServer("marriott-pms", log_level="WARNING",
                instructions="Marriott PMS: reservation lookups and stay-extension quotes. Reservation ids are 8 digits.")
READ = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False)
breaker = Breaker(threshold=3, cooldown_s=10)
CACHE = ROOT / "state" / "reservation_cache.json"

def _cache_put(r):
    c = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    c[r["reservation_id"]] = {**r, "as_of": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    CACHE.parent.mkdir(exist_ok=True); CACHE.write_text(json.dumps(c, indent=2))

def _cache_get(res_id):
    c = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    return c.get(res_id)

def _degrade(e: Exception, op: str):
    if isinstance(e, CircuitOpen):
        fail("circuit_open", str(e), retryable=True, retry_after_s=10, breaker=breaker.state)
    if isinstance(e, UpstreamTimeout):
        fail("upstream_timeout", str(e), retryable=True, retry_after_s=5, breaker=breaker.state)
    fail("upstream_unavailable", str(e), retryable=True, retry_after_s=30, breaker=breaker.state)

class Reservation(BaseModel):
    reservation_id: str
    member_id: str
    property: str
    arrival: str
    departure: str
    rate_plan: str
    stale: bool = False
    as_of: str | None = None
    degraded_reason: str | None = None
    breaker: str | None = None

class Quote(BaseModel):
    reservation_id: str
    extra_nights: int
    available: bool
    nightly_rate: float
    currency: str
    quote_id: str
    valid_minutes: int
    same_reservation: bool

class Change(BaseModel):
    change_id: str
    reservation_id: str
    extra_nights: int
    replayed: bool

@mcp.tool(annotations=READ)
async def get_reservation(reservation_id: str) -> Reservation:
    """Look up a reservation. If the PMS is slow or down, returns the last cached copy
    marked stale=true with its as_of time (never for prices)."""
    try:
        r = await guarded(breaker, upstream.get_reservation, reservation_id, timeout_s=TIMEOUT_S)
    except (UpstreamTimeout, CircuitOpen, upstream.UpstreamUnavailable) as e:
        cached = _cache_get(reservation_id)
        if cached:
            return Reservation(**{**cached, "stale": True, "degraded_reason": type(e).__name__, "breaker": breaker.state})
        _degrade(e, "get_reservation")
    if not r:
        fail("not_found", f"no reservation {reservation_id}", retryable=False)
    _cache_put(r)
    return Reservation(**r, stale=False)

@mcp.tool(annotations=READ)
async def quote_extension(reservation_id: str, extra_nights: int, ctx: Context) -> Quote:
    """Quote extra nights at the best available rate. Prices are never served from cache:
    if the PMS is unavailable this returns a retryable error."""
    if not 1 <= extra_nights <= 14:
        fail("invalid_nights", "extra_nights must be 1..14", retryable=False)
    await ctx.report_progress(0, 2, "checking inventory")
    try:
        q = await guarded(breaker, upstream.quote_extension, reservation_id, extra_nights, timeout_s=TIMEOUT_S)
    except KeyError:
        fail("not_found", f"no reservation {reservation_id}", retryable=False)
    except (UpstreamTimeout, CircuitOpen, upstream.UpstreamUnavailable) as e:
        _degrade(e, "quote_extension")
    await ctx.report_progress(2, 2, "priced")
    QUOTES[q["quote_id"]] = q
    return Quote(**q)

QUOTES: dict[str, dict] = {}
BOOKINGS: dict[str, dict] = {}

if MODE == "write":
    @mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True,
                                          idempotent_hint=True, open_world_hint=False))
    async def modify_booking(quote_id: str, idempotency_key: str) -> Change:
        """WRITE. Apply a quote to the reservation. Requires a quote from quote_extension in
        this session. Same idempotency_key returns the original change, never a second one."""
        if idempotency_key in BOOKINGS:
            return BOOKINGS[idempotency_key].model_copy(update={"replayed": True})
        q = QUOTES.get(quote_id)
        if not q:
            fail("quote_not_found", "call quote_extension first", retryable=False)
        out = Change(change_id="CHG-" + uuid.uuid4().hex[:8].upper(), reservation_id=q["reservation_id"],
                     extra_nights=q["extra_nights"], replayed=False)
        BOOKINGS[idempotency_key] = out
        return out

# ---- lab extension points (exercises 1 and 2) ----
from lab.ex1_resources import property_detail
from lab.ex2_prompts import extension_offer

@mcp.resource("pms://properties", mime_type="application/json", description="Property codes")
def properties() -> str:
    return json.dumps(sorted(data.PROPERTIES))

@mcp.resource("pms://properties/{code}", mime_type="application/json", description="One property (lab ex 1)")
def property_resource(code: str) -> str:
    return json.dumps(property_detail(code))

@mcp.prompt(description="Offer a stay extension to a guest (lab ex 2)")
def extension_offer_prompt(guest_first_name: str, extra_nights: int, nightly_rate: float, currency: str):
    return extension_offer(guest_first_name, extra_nights, nightly_rate, currency)

if __name__ == "__main__":
    if "--http" in sys.argv:
        mcp.run(transport="streamable-http", host="127.0.0.1", port=8765)
    else:
        mcp.run()
