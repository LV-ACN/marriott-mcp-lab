# M6 hands-on lab (55 min)

Run `python -m pytest tests/test_lab.py -q` after each exercise. Start state: 6 failed.

| # | File | Topic | Minutes |
|---|---|---|---|
| 1 | `lab/ex1_resources.py` | Resources: implement the `pms://properties/{code}` template | 8 |
| 2 | `lab/ex2_prompts.py` | Prompts: implement the `extension_offer_prompt` | 8 |
| 3 | `.cursor/mcp.json` | Config: remove the literal secret, add the HTTP server | 8 |
| 4 | `lab/ex4_permissions.py` | Permission boundaries: two deny rules for the Cursor hook | 13 |
| 5 | `lab/ex5_resilience.py` | Timeouts / unavailable: strict half-open breaker + retry policy | 13 |
| 6 | Cursor Agent | Use the servers from Cursor and observe approvals | 5 |

Exercise 3: `python -m scripts.check_mcp_json` must report `0 finding(s)`.
The HTTP server entry must be named `marriott-pms-http` with url `http://127.0.0.1:8765/mcp`.
Set the secret in your shell instead: `export LOYALTY_API_KEY=lab-key` (Windows: `setx LOYALTY_API_KEY lab-key`).
