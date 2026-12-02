"""Parse the error shape every lab server uses (see servers/errors.py)."""
import json

def tool_error(res) -> dict | None:
    """Return the parsed error dict for an is_error CallToolResult, else None."""
    if not res.is_error:
        return None
    text = res.content[0].text if res.content else ""
    i = text.find("{")
    try:
        return json.loads(text[i:]) if i >= 0 else {"error": "unstructured", "message": text}
    except json.JSONDecodeError:
        return {"error": "unstructured", "message": text.splitlines()[0][:200]}
