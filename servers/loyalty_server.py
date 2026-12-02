"""marriott-loyalty MCP server: tools, resources and prompts for Bonvoy.

    LOYALTY_MODE=read  python -m servers.loyalty_server     (default: read-only tools only)
    LOYALTY_MODE=write python -m servers.loyalty_server     (adds credit_points)
"""
from __future__ import annotations
import json, os, re, uuid
from pydantic import BaseModel, Field
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from backend import data, upstream
from servers.errors import fail

MODE = os.environ.get("LOYALTY_MODE", "read")
mcp = MCPServer("marriott-loyalty", log_level="WARNING", instructions="Bonvoy member, tier and benefit lookups. "
                "Member ids look like MBR-001. Never reveal full names; use masked ids.")
READ = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False)

def mask(mid: str) -> str:
    return mid[:4] + "**" + mid[-1:]

class Member(BaseModel):
    member_id_masked: str
    tier: str
    points: int
    nights_ytd: int

# ---------------- tools (model-controlled) ----------------
@mcp.tool(annotations=READ)
async def get_member(member_id: str = Field(pattern=r"^MBR-\d{3}$", description="Bonvoy id, e.g. MBR-003")) -> Member:
    """Return tier, points and nights this year for one Bonvoy member (masked id)."""
    try:
        m = await upstream.get_member(member_id)
    except upstream.UpstreamUnavailable as e:
        fail("upstream_unavailable", str(e), retryable=True, retry_after_s=30)
    if not m:
        fail("not_found", f"no member {member_id}", retryable=False)
    return Member(member_id_masked=mask(member_id), tier=m["tier"], points=m["points"], nights_ytd=m["nights_ytd"])

class CreditResult(BaseModel):
    txn_id: str
    member_id_masked: str
    credited: int
    balance: int
    approval_ticket: str | None
    replayed: bool

TXNS: dict[str, CreditResult] = {}          # idempotency_key -> result (per process; a DB in production)
APPROVAL = re.compile(r"^APR-\d{6}$")

if MODE == "write":
    @mcp.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False,
                                          idempotent_hint=True, open_world_hint=False))
    async def credit_points(member_id: str, points: int, reason: str, idempotency_key: str,
                            approval_ticket: str | None = None) -> CreditResult:
        """WRITE. Credit Bonvoy points to a member. More than 5,000 points needs an
        approval_ticket (APR-######). Re-sending the same idempotency_key returns the
        original transaction instead of crediting twice."""
        if idempotency_key in TXNS:
            return TXNS[idempotency_key].model_copy(update={"replayed": True})
        if member_id not in data.MEMBERS:
            fail("not_found", f"no member {member_id}", retryable=False)
        if points <= 0 or points > 50000:
            fail("invalid_amount", "points must be 1..50000", retryable=False)
        if points > 5000 and not (approval_ticket and APPROVAL.match(approval_ticket)):
            fail("approval_required", "credits above 5,000 points need approval_ticket APR-######",
                 retryable=False, threshold=5000)
        data.MEMBERS[member_id]["points"] += points
        out = CreditResult(txn_id="TXN-" + uuid.uuid4().hex[:8].upper(), member_id_masked=mask(member_id),
                           credited=points, balance=data.MEMBERS[member_id]["points"],
                           approval_ticket=approval_ticket, replayed=False)
        TXNS[idempotency_key] = out
        return out

# ---------------- resources (application-controlled) ----------------
@mcp.resource("loyalty://tiers", mime_type="application/json", description="Tier benefit table")
def tiers() -> str:
    return json.dumps(data.TIERS, indent=2)

@mcp.resource("loyalty://members/{member_id}", mime_type="application/json",
              description="Masked member profile for attaching to a chat")
def member_profile(member_id: str) -> str:
    m = data.MEMBERS.get(member_id)
    if not m:
        raise ValueError(f"no member {member_id}")
    return json.dumps({"member_id_masked": mask(member_id), "tier": m["tier"], "nights_ytd": m["nights_ytd"]})

# ---------------- prompts (user-controlled) ----------------
@mcp.prompt(description="Draft a late-checkout reply that follows tier policy")
def late_checkout_reply(tier: str, requested_time: str) -> str:
    allowed = data.TIERS.get(tier, {}).get("late_checkout")
    return (f"You are a Marriott front-office assistant. A {tier} member asks to check out at {requested_time}.\n"
            f"Policy: {tier} late checkout is {'until ' + allowed if allowed else 'not guaranteed'}, subject to availability.\n"
            "Write a two-sentence, warm reply. Never promise a time beyond policy and never mention fees.")

if __name__ == "__main__":
    mcp.run()
