"""LAB EXERCISE 5 — Timeouts and unavailable services (15 min).

Rebuild the circuit breaker the PMS server uses (see servers/resilience.py for the
interface), adding a stricter half-open rule, plus a retry helper for MCP CLIENTS.

class Breaker(threshold, cooldown_s, clock):
  state:  "closed" -> "open" after `threshold` consecutive failures
          "open"   -> "half_open" once cooldown_s has passed (use the injected clock)
          in half_open exactly ONE trial call is allowed: before() raises CircuitOpen
          for any further call until that trial reports success() or failure()
          success() in half_open -> "closed" (failures reset)
          failure() in half_open -> "open" again (cooldown restarts)
  before()  raises CircuitOpen when the call must not go upstream

def retry_delay(error: dict, attempt: int) -> float | None:
  error is the parsed JSON from a tool error ({"error", "retryable", "retry_after_s"?}).
  Return None if not retryable or attempt >= 3 (attempts are 1-based).
  Otherwise return retry_after_s if present, else 0.5 * 2 ** (attempt - 1)  (0.5, 1, 2).
"""
import time

class CircuitOpen(Exception): ...

class Breaker:
    def __init__(self, threshold=3, cooldown_s=10.0, clock=time.monotonic):
        # TODO(lab-5)
        raise NotImplementedError

def retry_delay(error: dict, attempt: int) -> float | None:
    # TODO(lab-5)
    raise NotImplementedError
