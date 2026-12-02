"""Show the raw JSON-RPC lifecycle over stdio, with no SDK on the client side.

    python -m scripts.raw_stdio
"""
import json, os, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def main():
    p = subprocess.Popen([sys.executable, "-m", "servers.loyalty_server"], cwd=ROOT, text=True,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         env={**os.environ, "PYTHONPATH": str(ROOT)})
    def send(msg, expect_reply=True):
        line = json.dumps(msg); print(f"  -> {line[:150]}")
        p.stdin.write(line + "\n"); p.stdin.flush()
        if expect_reply:
            r = p.stdout.readline().strip(); print(f"  <- {r[:150]}{'...' if len(r) > 150 else ''}")
            return json.loads(r)
    send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-11-25", "capabilities": {},
        "clientInfo": {"name": "raw-host", "version": "0.1"}}})
    send({"jsonrpc": "2.0", "method": "notifications/initialized"}, expect_reply=False)
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
          "params": {"name": "get_member", "arguments": {"member_id": "MBR-003"}}})
    p.stdin.close(); p.wait(timeout=5)
    print("  (stdin closed -> server exits: that is the stdio shutdown)")

if __name__ == "__main__":
    main()
