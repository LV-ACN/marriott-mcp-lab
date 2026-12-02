"""LAB EXERCISE 4 — Permission boundaries (15 min).

hooks/mcp_guard.py (Cursor beforeMCPExecution hook) calls extra_rules(event) after
its built-in checks. Return a list of deny reasons ([] = no objection).

event looks like:  {"tool_name": "credit_points", "tool_input": {...} or "<json string>", ...}

Implement two rules:
  "pii_in_arguments"   any string argument (top level) contains an e-mail address
                       or a 13–16 digit card number (spaces or dashes allowed between digits)
  "bulk_credit_needs_finance"
                       credit_points with points > 20000 is denied even WITH an approval ticket
                       (finance must run bulk credits)
Accept tool_input as a dict or a JSON string.
"""

def extra_rules(event: dict) -> list[str]:
    # TODO(lab-4): implement, then delete the raise
    raise NotImplementedError
