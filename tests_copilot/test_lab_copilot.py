"""Copilot / VS Code track check for Exercise 3 (config only). Fails on a fresh repo.

    python -m pytest tests_copilot -q

Deliberately kept outside tests/ so the main suite's "13 passed" count
(python -m pytest tests -q) is unaffected for Cursor-track learners who never touch
.vscode/mcp.json. Mirrors tests/test_lab.py's Exercise 3 checks, but against
.vscode/mcp.json instead of .cursor/mcp.json. This is the only exercise whose starter
config differs by track; exercises 1, 2, 4, 5 are verified identically regardless of
which agent you use, via tests/test_lab.py.
"""
import json, pathlib
from scripts.check_mcp_json import check

ROOT = pathlib.Path(__file__).resolve().parents[1]

def test_ex3_vscode_mcp_json_clean():
    assert check(ROOT / ".vscode" / "mcp.json") == []

def test_ex3_vscode_http_server_reachable_entry():
    cfg = json.loads((ROOT / ".vscode" / "mcp.json").read_text())["servers"]["marriott-pms-http"]
    assert cfg.get("type") == "http" and cfg.get("url") == "http://127.0.0.1:8765/mcp"
    assert set(cfg) <= {"type", "url", "headers"}
