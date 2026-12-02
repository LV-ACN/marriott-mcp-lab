"""One error shape for every tool failure, so the agent (and the host) can branch on it."""
import json
from mcp.server.mcpserver.exceptions import ToolError

def fail(code: str, message: str, *, retryable: bool, **extra):
    """Raise a tool error. MCPServer returns it as a CallToolResult with is_error=true."""
    raise ToolError(json.dumps({"error": code, "message": message, "retryable": retryable, **extra}))
