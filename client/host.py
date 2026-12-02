"""A minimal MCP HOST: reads .cursor/mcp.json the way Cursor does, creates one CLIENT
per configured SERVER, and talks to it over stdio or Streamable HTTP.

    python -m client.host --list                          # servers in mcp.json
    python -m client.host marriott-loyalty --inspect      # initialize + list everything
    python -m client.host marriott-pms --call get_reservation '{"reservation_id":"84213377"}'
"""
from __future__ import annotations
import argparse, asyncio, json, os, re, sys
import httpx2
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / ".cursor" / "mcp.json"
VAR = re.compile(r"\$\{(env:[A-Za-z_][A-Za-z0-9_]*|workspaceFolder|userHome)\}")

def interpolate(value: str) -> str:
    def sub(m):
        k = m.group(1)
        if k == "workspaceFolder": return str(ROOT)
        if k == "userHome": return str(Path.home())
        return os.environ.get(k[4:], "")
    return VAR.sub(sub, value)

def load_config(path: Path = CONFIG) -> dict:
    return json.loads(path.read_text())["mcpServers"]

def read_env_file(p: str) -> dict:
    out = {}
    for line in Path(interpolate(p)).read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1); out[k.strip()] = v.strip()
    return out

@asynccontextmanager
async def connect(name: str, cfg: dict | None = None, timeout_s: float | None = None):
    """Yield an initialized ClientSession for one configured server."""
    cfg = cfg or load_config()[name]
    rt = float(timeout_s) if timeout_s else None
    if "url" in cfg:
        headers = {k: interpolate(v) for k, v in cfg.get("headers", {}).items()}
        async with AsyncExitStack() as stack:
            http_client = await stack.enter_async_context(httpx2.AsyncClient(headers=headers)) if headers else None
            r, w = await stack.enter_async_context(
                streamable_http_client(interpolate(cfg["url"]), http_client=http_client))
            s = await stack.enter_async_context(ClientSession(r, w, read_timeout_seconds=rt))
            yield s, await s.initialize()
    else:
        env = {**os.environ, "PYTHONPATH": str(ROOT)}
        if cfg.get("envFile"): env.update(read_env_file(cfg["envFile"]))
        env.update({k: interpolate(v) for k, v in cfg.get("env", {}).items()})
        params = StdioServerParameters(command=interpolate(cfg["command"]) if cfg["command"] != "python" else sys.executable,
                                       args=[interpolate(a) for a in cfg.get("args", [])], env=env, cwd=str(ROOT))
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w, read_timeout_seconds=rt) as s:
                yield s, await s.initialize()

async def inspect(name: str):
    async with connect(name) as (s, init):
        print(f"  protocolVersion  {init.protocol_version}")
        print(f"  serverInfo       {init.server_info.name} {init.server_info.version}")
        caps = init.capabilities.model_dump(exclude_none=True)
        print(f"  capabilities     {json.dumps(caps)}")
        for t in (await s.list_tools()).tools:
            a = t.annotations
            print(f"  tool      {t.name:<18} readOnly={a.read_only_hint if a else None}  destructive={a.destructive_hint if a else None}")
        for r in (await s.list_resources()).resources:
            print(f"  resource  {r.uri}")
        for r in (await s.list_resource_templates()).resource_templates:
            print(f"  template  {r.uri_template}")
        for p in (await s.list_prompts()).prompts:
            print(f"  prompt    {p.name}({', '.join(a.name for a in p.arguments or [])})")

async def call(name: str, tool: str, args: dict):
    async with connect(name) as (s, _):
        res = await s.call_tool(tool, args)
        print(json.dumps({"isError": res.is_error, "structuredContent": res.structured_content,
                          "text": [c.text for c in res.content if hasattr(c, "text")]}, indent=2))

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("server", nargs="?"); ap.add_argument("--list", action="store_true")
    ap.add_argument("--inspect", action="store_true"); ap.add_argument("--call", nargs=2, metavar=("TOOL", "JSON"))
    a = ap.parse_args(argv)
    if a.list or not a.server:
        for n, c in load_config().items():
            print(f"  {n:<24} {'http  ' + c['url'] if 'url' in c else 'stdio ' + c['command'] + ' ' + ' '.join(c.get('args', []))}")
        return
    if a.call:
        asyncio.run(call(a.server, a.call[0], json.loads(a.call[1])))
    else:
        asyncio.run(inspect(a.server))

if __name__ == "__main__":
    main()
