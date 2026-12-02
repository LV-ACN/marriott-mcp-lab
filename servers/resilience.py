"""Reference timeout + circuit breaker used by the PMS server (lab exercise 5 rebuilds this)."""
from __future__ import annotations
import asyncio, time

class UpstreamTimeout(Exception): ...
class CircuitOpen(Exception): ...

class Breaker:
    def __init__(self, threshold=3, cooldown_s=10.0, clock=time.monotonic):
        self.threshold, self.cooldown_s, self.clock = threshold, cooldown_s, clock
        self.failures, self.opened_at = 0, None

    @property
    def state(self) -> str:
        if self.opened_at is None:
            return "closed"
        return "half_open" if self.clock() - self.opened_at >= self.cooldown_s else "open"

    def before(self):
        if self.state == "open":
            raise CircuitOpen(f"circuit open; retry in {self.cooldown_s - (self.clock() - self.opened_at):.0f}s")

    def success(self):
        self.failures, self.opened_at = 0, None

    def failure(self):
        self.failures += 1
        if self.state == "half_open" or self.failures >= self.threshold:
            self.opened_at = self.clock()

async def guarded(breaker: Breaker, coro_fn, *args, timeout_s=2.0):
    breaker.before()
    try:
        out = await asyncio.wait_for(coro_fn(*args), timeout=timeout_s)
    except asyncio.TimeoutError:
        breaker.failure(); raise UpstreamTimeout(f"upstream exceeded {timeout_s}s")
    except Exception:
        breaker.failure(); raise
    breaker.success()
    return out
