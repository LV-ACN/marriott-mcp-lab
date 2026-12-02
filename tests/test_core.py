"""What the demo relies on.   python -m pytest tests/test_core.py -q"""
import asyncio, json, subprocess, sys, time, pathlib
import pytest
from mcp.shared.exceptions import MCPError
from client.host import connect, load_config
from client.errors import tool_error
from scripts.check_mcp_json import check

ROOT = pathlib.Path(__file__).resolve().parents[1]
run = asyncio.run

def chaos(*a): subprocess.run([sys.executable, "-m", "scripts.chaos", *a], cwd=ROOT, capture_output=True)

def test_lifecycle_and_primitives():
    async def go():
        async with connect("marriott-loyalty") as (s, init):
            assert init.protocol_version == "2025-11-25"
            assert init.capabilities.tools and init.capabilities.resources and init.capabilities.prompts
            tools = {t.name: t for t in (await s.list_tools()).tools}
            assert set(tools) == {"get_member"} and tools["get_member"].annotations.read_only_hint
            r = await s.call_tool("get_member", {"member_id": "MBR-003"})
            assert r.structured_content["tier"] == "Titanium" and "MBR-**3" == r.structured_content["member_id_masked"]
            rr = await s.read_resource("loyalty://members/MBR-003")
            assert json.loads(rr.contents[0].text)["tier"] == "Titanium"
            p = await s.get_prompt("late_checkout_reply", {"tier": "Gold", "requested_time": "16:00"})
            assert "until 14:00" in p.messages[0].content.text
    run(go())

def test_write_requires_approval_and_is_idempotent():
    async def go():
        async with connect("marriott-loyalty-write") as (s, _):
            r = await s.call_tool("credit_points", {"member_id": "MBR-002", "points": 8000, "reason": "x", "idempotency_key": "t1"})
            assert tool_error(r)["error"] == "approval_required"
            a = {"member_id": "MBR-002", "points": 8000, "reason": "x", "idempotency_key": "t2", "approval_ticket": "APR-000001"}
            r1, r2 = await s.call_tool("credit_points", a), await s.call_tool("credit_points", a)
            assert r1.structured_content["txn_id"] == r2.structured_content["txn_id"] and r2.structured_content["replayed"]
            assert r1.structured_content["balance"] == r2.structured_content["balance"]
    run(go())

def test_timeout_breaker_and_stale_cache():
    async def go():
        async with connect("marriott-pms") as (s, _):
            r = await s.call_tool("get_reservation", {"reservation_id": "84213377"})      # warm cache
            assert r.structured_content["stale"] is False
            chaos("--latency", "5")
            for _ in range(3):
                t0 = time.monotonic()
                r = await s.call_tool("quote_extension", {"reservation_id": "84213377", "extra_nights": 2})
                assert tool_error(r)["error"] == "upstream_timeout" and time.monotonic() - t0 < 3.5
            t0 = time.monotonic()
            r = await s.call_tool("quote_extension", {"reservation_id": "84213377", "extra_nights": 2})
            assert tool_error(r)["error"] == "circuit_open" and time.monotonic() - t0 < 0.5
            r = await s.call_tool("get_reservation", {"reservation_id": "84213377"})
            assert r.structured_content["stale"] is True
    run(go())

def test_client_side_timeout():
    chaos("--latency", "5")
    cfg = load_config()["marriott-pms"]; cfg = {**cfg, "env": {**cfg["env"], "PMS_UPSTREAM_TIMEOUT_S": "10"}}
    async def go():
        async with connect("x", cfg) as (s, _):
            with pytest.raises(MCPError):
                await s.call_tool("quote_extension", {"reservation_id": "84213377", "extra_nights": 1},
                                  read_timeout_seconds=1)
    run(go())

def test_upstream_down_is_retryable_error():
    chaos("--down")
    async def go():
        async with connect("marriott-loyalty") as (s, _):
            e = tool_error(await s.call_tool("get_member", {"member_id": "MBR-001"}))
            assert e["error"] == "upstream_unavailable" and e["retryable"] is True
    run(go())

def test_hook_denies_unsafe_writes():
    def hook(ev):
        return json.loads(subprocess.run([sys.executable, "hooks/mcp_guard.py"], cwd=ROOT, input=json.dumps(ev),
                                         capture_output=True, text=True).stdout)["permission"]
    assert hook({"tool_name": "modify_booking", "tool_input": {"quote_id": "Q"}}) == "deny"
    assert hook({"tool_name": "credit_points", "tool_input": {"points": 9000, "idempotency_key": "k"}}) == "deny"
    assert hook({"tool_name": "get_member", "tool_input": "{\"member_id\": \"MBR-001\"}"}) == "allow"

def test_mcp_json_checker(tmp_path):
    p = tmp_path / "mcp.json"
    p.write_text(json.dumps({"mcpServers": {"a": {"command": "x", "url": "y", "env": {"API_TOKEN": "abc"}}}}))
    f = check(p)
    assert any("exactly one of command" in x for x in f) and any("literal secret" in x for x in f)
    assert any("missing_server: marriott-pms-http" in x for x in f)
