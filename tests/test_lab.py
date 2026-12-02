"""Hands-on lab checks. All 6 FAIL on a fresh repo.   python -m pytest tests/test_lab.py -q"""
import asyncio, json, pathlib
import pytest
from client.host import connect
from scripts.check_mcp_json import check
from lab.ex4_permissions import extra_rules
from lab import ex5_resilience as ex5

ROOT = pathlib.Path(__file__).resolve().parents[1]
run = asyncio.run

def test_ex1_resource_template():
    async def go():
        async with connect("marriott-pms") as (s, _):
            t = [x.uri_template for x in (await s.list_resource_templates()).resource_templates]
            assert "pms://properties/{code}" in t
            d = json.loads((await s.read_resource("pms://properties/LONCY")).contents[0].text)
            assert d == {"code": "LONCY", "name": "Courtyard London City Airport", "brand": "Courtyard",
                         "region": "EMEA", "currency": "GBP"}
            with pytest.raises(Exception):
                await s.read_resource("pms://properties/XXXXX")
    run(go())

def test_ex2_prompt():
    async def go():
        async with connect("marriott-pms") as (s, _):
            p = await s.get_prompt("extension_offer_prompt", {"guest_first_name": "Lea", "extra_nights": "2",
                                                              "nightly_rate": "164", "currency": "GBP"})
            assert [m.role for m in p.messages] == ["user", "assistant"]
            t = p.messages[0].content.text
            assert "Lea" in t and "2 extra nights at 164.00 GBP per night" in t
            assert "Do not promise upgrades or benefits." in t and p.messages[1].content.text == "Draft:"
            with pytest.raises(Exception):
                await s.get_prompt("extension_offer_prompt", {"guest_first_name": "Lea", "extra_nights": "20",
                                                              "nightly_rate": "164", "currency": "GBP"})
    run(go())

def test_ex3_mcp_json_clean():
    assert check(ROOT / ".cursor" / "mcp.json") == []

def test_ex3_http_server_reachable_entry():
    cfg = json.loads((ROOT / ".cursor" / "mcp.json").read_text())["mcpServers"]["marriott-pms-http"]
    assert cfg == {"url": "http://127.0.0.1:8765/mcp"} or set(cfg) <= {"url", "headers"}

def test_ex4_hook_rules():
    assert extra_rules({"tool_name": "get_member", "tool_input": {"member_id": "MBR-001"}}) == []
    assert "pii_in_arguments" in extra_rules({"tool_name": "credit_points", "tool_input":
                                              {"reason": "guest jane.doe@example.com complained", "points": 100}})
    assert "pii_in_arguments" in extra_rules({"tool_name": "x", "tool_input": json.dumps({"note": "card 4111 1111 1111 1111"})})
    assert "bulk_credit_needs_finance" in extra_rules({"tool_name": "credit_points", "tool_input":
                                                       {"points": 25000, "approval_ticket": "APR-123456", "idempotency_key": "k"}})
    assert extra_rules({"tool_name": "credit_points", "tool_input": {"points": 15000, "approval_ticket": "APR-123456"}}) == []

def test_ex5_breaker_and_retry():
    now = [0.0]; b = ex5.Breaker(threshold=2, cooldown_s=10, clock=lambda: now[0])
    b.before(); b.failure(); assert b.state == "closed"
    b.before(); b.failure(); assert b.state == "open"
    with pytest.raises(ex5.CircuitOpen): b.before()
    now[0] = 10.5; assert b.state == "half_open"
    b.before()                                   # the one trial call
    with pytest.raises(ex5.CircuitOpen): b.before()
    b.failure(); assert b.state == "open"
    now[0] = 21.0; b.before(); b.success(); assert b.state == "closed"; b.before()
    assert ex5.retry_delay({"error": "x", "retryable": False}, 1) is None
    assert ex5.retry_delay({"error": "x", "retryable": True, "retry_after_s": 5}, 1) == 5
    assert [ex5.retry_delay({"retryable": True}, a) for a in (1, 2, 3)] == [0.5, 1.0, None]
