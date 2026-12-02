# marriott-mcp-lab — M6 MCP Deep Dive (demo + hands-on lab)

Two MCP servers for synthetic Marriott data (Loyalty, PMS), a minimal MCP host that reads
`.cursor/mcp.json` like Cursor does, a Cursor `beforeMCPExecution` hook, and a fake upstream
you can make slow or unavailable. Runs offline; no API keys; Python 3.10+.

```bash
python -m venv .venv && source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest tests/test_core.py -q                     # 7 passed (about 90 s: servers start per test)
python -m servers.pms_server --http                        # terminal 2 (for demo 1 and lab ex 3)
python demo.py 1                                           # ... through 6
python -m client.host marriott-loyalty --inspect           # any server in .cursor/mcp.json
python -m pytest tests/test_lab.py -q                      # hands-on lab: 6 failed until done
```

| Demo | Subtopic | Shows |
|---|---|---|
| `demo.py 1` | Host, client, server | Raw JSON-RPC over stdio, SDK host, same server over Streamable HTTP |
| `demo.py 2` | Tools, resources, prompts | Structured tool output, schema rejection, resource + template, prompt |
| `demo.py 3` | `.cursor/mcp.json` | What Cursor launches; linter finds a literal secret and a missing server |
| `demo.py 4` | Read/write permission boundaries | Read vs write servers, approval threshold, idempotent replay, hook deny |
| `demo.py 5` | Timeouts | 2 s server deadline, circuit breaker, stale cached read, 1 s client timeout |
| `demo.py 6` | Unavailable services | Upstream down (retryable error), server process missing |

Fault injection: `python -m scripts.chaos --latency 5 | --down | --reset` (lab-only, not part of MCP).
The SDK in this repo speaks MCP protocol version 2025-11-25 (initialize handshake). The 2026-07-28
specification removes the handshake and sessions; see the deck for what changes.
