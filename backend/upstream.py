"""Fake PMS / Loyalty upstream with switchable latency and outages.

The chaos state lives in state/chaos.json and is read on every call, so an
instructor can make the upstream slow or down WITHOUT restarting MCP servers:

    python -m scripts.chaos --latency 5     # every upstream call takes 5 s
    python -m scripts.chaos --down          # every upstream call fails to connect
    python -m scripts.chaos --reset
"""
from __future__ import annotations
import asyncio, json, uuid
from pathlib import Path
from backend import data

ROOT = Path(__file__).resolve().parents[1]
CHAOS = ROOT / "state" / "chaos.json"

class UpstreamUnavailable(Exception):
    """Connection refused / DNS failure / 503 from the system of record."""

def chaos() -> dict:
    try:
        return json.loads(CHAOS.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {"latency_s": 0.0, "down": False}

async def _io(min_latency=0.05):
    c = chaos()
    if c.get("down"):
        raise UpstreamUnavailable("upstream refused connection (system of record down)")
    await asyncio.sleep(max(min_latency, float(c.get("latency_s", 0))))

async def get_reservation(res_id: str) -> dict | None:
    await _io()
    r = data.RESERVATIONS.get(res_id)
    return {"reservation_id": res_id, **r} if r else None

async def quote_extension(res_id: str, nights: int) -> dict:
    await _io()
    r = data.RESERVATIONS[res_id]
    p = data.PROPERTIES[r["property"]]
    return {"reservation_id": res_id, "extra_nights": nights, "available": True,
            "nightly_rate": p["bar"], "currency": p["currency"],
            "quote_id": "Q-" + uuid.uuid4().hex[:6].upper(), "valid_minutes": 15,
            "same_reservation": r["rate_plan"] != "PREPAY"}

async def get_member(member_id: str) -> dict | None:
    await _io()
    return data.MEMBERS.get(member_id)
