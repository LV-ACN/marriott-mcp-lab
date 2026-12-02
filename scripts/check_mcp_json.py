"""Lint an MCP config file against the team's rules.

Understands two shapes: Cursor's .cursor/mcp.json ("mcpServers") and VS Code / GitHub
Copilot's .vscode/mcp.json ("servers") — same rules apply to either.

    python -m scripts.check_mcp_json [path]       # defaults to .cursor/mcp.json
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRET_KEY = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD)", re.I)
SAFE_PREFIXES = ("${env:", "${input:")
REQUIRED = {
    "marriott-loyalty":       {"env": {"LOYALTY_MODE": "read"}},
    "marriott-loyalty-write": {"env": {"LOYALTY_MODE": "write"}},
    "marriott-pms":           {"env": {"PMS_MODE": "read"}},
    "marriott-pms-http":      {"url": "http://127.0.0.1:8765/mcp"},
}

def check(path: Path) -> list[str]:
    try:
        cfg = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        return [f"invalid_json: {e}"]
    servers = cfg.get("mcpServers") or cfg.get("servers")
    if not isinstance(servers, dict):
        return ["missing_mcpServers_or_servers_object"]
    out = []
    for name, s in servers.items():
        has_cmd, has_url = "command" in s, "url" in s
        if has_cmd == has_url:
            out.append(f"{name}: needs exactly one of command (stdio) or url (http)")
        if has_url and "envFile" in s:
            out.append(f"{name}: envFile only works for stdio servers")
        for k, v in {**s.get("env", {}), **s.get("headers", {})}.items():
            if SECRET_KEY.search(k) and not str(v).startswith(SAFE_PREFIXES):
                out.append(f"{name}: literal secret in {k}; use ${{env:{k}}} or ${{input:<id>}}")
    for name, rule in REQUIRED.items():
        s = servers.get(name)
        if not s:
            out.append(f"missing_server: {name}"); continue
        for k, v in rule.get("env", {}).items():
            if s.get("env", {}).get(k) != v:
                out.append(f"{name}: env {k} must be {v!r}")
        if "url" in rule and s.get("url") != rule["url"]:
            out.append(f"{name}: url must be {rule['url']}")
    return out

def main(argv=None):
    p = Path((argv or sys.argv[1:] or [str(ROOT / ".cursor" / "mcp.json")])[0])
    f = check(p)
    print(f"  {p.name}: {len(f)} finding(s)")
    for x in f: print(f"    - {x}")
    sys.exit(1 if f else 0)

if __name__ == "__main__":
    main()
