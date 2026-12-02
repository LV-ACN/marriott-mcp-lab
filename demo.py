"""Scripted live demo for M6 MCP Deep Dive.   python demo.py 1 .. 6  |  python demo.py all
Scenario 1 also needs the HTTP server:   python -m servers.pms_server --http   (second terminal)"""
import asyncio, json, subprocess, sys, time
from client.host import connect, load_config, inspect
from mcp.shared.exceptions import MCPError

from client.errors import tool_error as err
sys.stdout.reconfigure(line_buffering=True)

def h(t): print(f"\n=== {t} ===")

async def s1():
    h("1 Host, client, server: lifecycle over stdio and Streamable HTTP")
    subprocess.run([sys.executable, "-m", "scripts.raw_stdio"])
    print("  --- same server via the SDK host (stdio) ---")
    await inspect("marriott-loyalty")
    print("  --- PMS server over Streamable HTTP (127.0.0.1:8765/mcp) ---")
    try:
        async with connect("http", {"url": "http://127.0.0.1:8765/mcp"}) as (s, init):
            tools = [t.name for t in (await s.list_tools()).tools]
            print(f"  http  {init.server_info.name}  protocolVersion={init.protocol_version}  tools={tools}")
    except Exception as e:
        print(f"  http server not running ({type(e).__name__}); start: python -m servers.pms_server --http")

async def s2():
    h("2 Tools, resources and prompts")
    async with connect("marriott-loyalty") as (s, _):
        r = await s.call_tool("get_member", {"member_id": "MBR-003"})
        print(f"  tool     get_member -> structuredContent {r.structured_content}")
        r = await s.call_tool("get_member", {"member_id": "MBR-9"})
        print(f"  tool     get_member(MBR-9) -> isError={r.is_error}: {r.content[0].text.splitlines()[0][:80]} (schema rejects it)")
        rr = await s.read_resource("loyalty://members/MBR-003")
        print(f"  resource loyalty://members/MBR-003 -> {rr.contents[0].text}")
        rr = await s.read_resource("loyalty://tiers")
        print(f"  resource loyalty://tiers -> {len(json.loads(rr.contents[0].text))} tiers")
        p = await s.get_prompt("late_checkout_reply", {"tier": "Gold", "requested_time": "16:00"})
        print(f"  prompt   late_checkout_reply -> {p.messages[0].role}: {p.messages[0].content.text[:120]}...")

async def s3():
    h("3 .cursor/mcp.json: what Cursor will launch")
    for n, c in load_config().items():
        print(f"  {n:<24} {'http' if 'url' in c else 'stdio'}  env={c.get('env', {})}")
    subprocess.run([sys.executable, "-m", "scripts.check_mcp_json"])

async def s4():
    h("4 Permission boundaries: read vs write")
    async with connect("marriott-loyalty") as (s, _):
        print(f"  read server tools : {[t.name for t in (await s.list_tools()).tools]}")
    async with connect("marriott-loyalty-write") as (s, _):
        tools = {t.name: t for t in (await s.list_tools()).tools}
        a = tools["credit_points"].annotations
        print(f"  write server tools: {list(tools)}  credit_points readOnly={a.read_only_hint} idempotent={a.idempotent_hint}")
        r = await s.call_tool("credit_points", {"member_id": "MBR-001", "points": 8000, "reason": "service recovery", "idempotency_key": "case-4471"})
        print(f"  8000 pts, no ticket   -> isError={r.is_error} {err(r)['error']}")
        args = {"member_id": "MBR-001", "points": 8000, "reason": "service recovery", "idempotency_key": "case-4471", "approval_ticket": "APR-104233"}
        r1 = await s.call_tool("credit_points", args); r2 = await s.call_tool("credit_points", args)
        print(f"  with APR-104233       -> {r1.structured_content['txn_id']} balance={r1.structured_content['balance']}")
        print(f"  same key again        -> {r2.structured_content['txn_id']} replayed={r2.structured_content['replayed']} balance={r2.structured_content['balance']}")
    print("  --- Cursor beforeMCPExecution hook (hooks/mcp_guard.py) ---")
    for ev in [{"tool_name": "credit_points", "tool_input": {"member_id": "MBR-001", "points": 8000, "idempotency_key": "k"}},
               {"tool_name": "modify_booking", "tool_input": {"quote_id": "Q-1"}},
               {"tool_name": "get_member", "tool_input": {"member_id": "MBR-001"}}]:
        out = subprocess.run([sys.executable, "hooks/mcp_guard.py"], input=json.dumps(ev), capture_output=True, text=True).stdout
        d = json.loads(out); print(f"  {ev['tool_name']:<15} -> {d['permission']:<5} {d.get('user_message', '')}")

async def s5():
    h("5 Timeouts: server-side deadline, stale reads, circuit breaker, client-side timeout")
    try:
        async with connect("marriott-pms") as (s, _):
            r = await s.call_tool("get_reservation", {"reservation_id": "84213377"})
            print(f"  get_reservation (healthy) stale={r.structured_content['stale']}  -> cached")
            subprocess.run([sys.executable, "-m", "scripts.chaos", "--latency", "5"])
            for i in range(1, 5):
                t0 = time.monotonic()
                r = await s.call_tool("quote_extension", {"reservation_id": "84213377", "extra_nights": 2})
                e = err(r); print(f"  quote #{i}  {time.monotonic()-t0:4.1f}s  isError={r.is_error} {e.get('error')} breaker={e.get('breaker')}")
            t0 = time.monotonic()
            r = await s.call_tool("get_reservation", {"reservation_id": "84213377"})
            d = r.structured_content
            print(f"  get_reservation {time.monotonic()-t0:4.1f}s  stale={d.get('stale')} as_of={d.get('as_of')} reason={d.get('degraded_reason')}")
        print("  --- client-side timeout: host gives up after 1 s (server timeout raised to 10 s) ---")
        cfg = load_config()["marriott-pms"]; cfg = {**cfg, "env": {**cfg["env"], "PMS_UPSTREAM_TIMEOUT_S": "10"}}
        async with connect("pms-slow", cfg) as (s, _):
            t0 = time.monotonic()
            try:
                await s.call_tool("quote_extension", {"reservation_id": "84213377", "extra_nights": 2},
                                  read_timeout_seconds=1)
            except MCPError as e:
                print(f"  client timeout {time.monotonic()-t0:4.1f}s  MCPError: {e.error.message[:80]}")
    finally:
        subprocess.run([sys.executable, "-m", "scripts.chaos", "--reset"])

async def s6():
    h("6 Unavailable services: upstream down, server missing")
    subprocess.run([sys.executable, "-m", "scripts.chaos", "--down"])
    try:
        async with connect("marriott-loyalty") as (s, _):
            r = await s.call_tool("get_member", {"member_id": "MBR-003"})
            print(f"  upstream down -> isError={r.is_error} {err(r)}")
    finally:
        subprocess.run([sys.executable, "-m", "scripts.chaos", "--reset"])
    bad = {"command": "python", "args": ["-m", "servers.does_not_exist"]}
    t0 = time.monotonic()
    try:
        async with connect("broken", bad, timeout_s=5) as (s, _):
            pass
    except BaseException as e:
        while isinstance(e, BaseExceptionGroup): e = e.exceptions[0]
        print(f"  server missing -> {type(e).__name__}: {e} after {time.monotonic()-t0:.1f}s")
    async with connect("marriott-pms") as (s, _):
        print(f"  other servers unaffected: marriott-pms still serves {len((await s.list_tools()).tools)} tools")

S = {"1": s1, "2": s2, "3": s3, "4": s4, "5": s5, "6": s6}
if __name__ == "__main__":
    keys = sys.argv[1:] or ["all"]
    for k in (S if keys[0] == "all" else keys):
        asyncio.run(S[k]())
