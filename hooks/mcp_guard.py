#!/usr/bin/env python3
"""Cursor beforeMCPExecution hook: last line of defence for MCP WRITE tools.

Reads one JSON event on stdin, prints one JSON decision on stdout, and appends an audit line.
Only "deny" is relied on: Cursor's own approval settings still decide when to ask.
"""
import json, re, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
WRITE_TOOLS = {"credit_points", "modify_booking"}
APPROVAL = re.compile(r"^APR-\d{6}$")

def base_decision(event: dict) -> list[str]:
    tool = event.get("tool_name", "")
    args = event.get("tool_input") or {}
    if isinstance(args, str):
        try: args = json.loads(args)
        except json.JSONDecodeError: args = {}
    reasons = []
    if tool in WRITE_TOOLS and not args.get("idempotency_key"):
        reasons.append("write_without_idempotency_key")
    if tool == "credit_points" and int(args.get("points", 0)) > 5000 and not APPROVAL.match(str(args.get("approval_ticket", ""))):
        reasons.append("credit_over_5000_without_approval")
    return reasons

def decide(event: dict) -> dict:
    reasons = base_decision(event)
    try:
        from lab.ex4_permissions import extra_rules       # lab exercise 4
        reasons += extra_rules(event)
    except NotImplementedError:
        pass
    if reasons:
        return {"permission": "deny", "user_message": f"Blocked by MCP guard: {', '.join(reasons)}",
                "agent_message": f"Tool call denied ({', '.join(reasons)}). Do not retry with the same arguments."}
    return {"permission": "allow"}

def main():
    event = json.loads(sys.stdin.read() or "{}")
    out = decide(event)
    log = ROOT / "state" / "mcp_audit.log"; log.parent.mkdir(exist_ok=True)
    with log.open("a") as f:
        f.write(json.dumps({"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "tool": event.get("tool_name"), "decision": out["permission"]}) + "\n")
    print(json.dumps(out))

if __name__ == "__main__":
    main()
