# MCP lab conventions

- Servers: `servers/loyalty_server.py` and `servers/pms_server.py` (MCPServer, MCP Python SDK 2.x).
- Read tools carry `ToolAnnotations(read_only_hint=True)`. Write tools live only in `*_MODE=write`
  servers, require an `idempotency_key`, and are never added to a read server.
- Every tool failure uses `servers/errors.fail(code, message, retryable=..., ...)`. Never raise bare exceptions.
- Prices are never served from cache. Reservation reads may degrade to `stale=true` with `as_of`.
- Never put secrets in `.vscode/mcp.json`; use an `inputs` entry + `${input:<id>}` (a masked prompt
  VS Code stores securely). Run `python -m scripts.check_mcp_json .vscode/mcp.json`.
- Lab exercises live in `lab/*.py` for every track. Exercise 3's config task is the one exception:
  Cursor edits `.cursor/mcp.json`, Copilot edits `.vscode/mcp.json` — same rules, different file.
  Check with `python -m pytest tests/test_lab.py -q` (Cursor) or add
  `python -m pytest tests_copilot -q` (Copilot, Exercise 3's config only).
- GitHub Copilot's Agent mode has no equivalent to Cursor's `beforeMCPExecution` hook — there is no
  scriptable pre-tool-call veto here, only a manual "Continue" confirmation. `hooks/mcp_guard.py`
  and Exercise 4 are still fully correct and pytest-verified either way; they just aren't wired into
  a live Copilot chat session the way they are in Cursor. In Exercise 6's guarded-write scenario,
  expect the denial to come from the server's own `approval_required` check instead.
