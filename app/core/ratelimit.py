"""In-memory sliding-window rate limiter.

Per process: right for a single free-tier instance (run one uvicorn worker). If you scale out,
swap `SlidingWindowLimiter` for a shared store; callers only use `.check(key)`.
Clock is injectable so tests never sleep."""
import threading
import time
from collections import deque
from functools import lru_cache
from typing import Callable

from fastapi import Request

from app.core.config import settings
from app.core.errors import RateLimitError


class SlidingWindowLimiter:
    def __init__(self, limit: int, window: float = 60.0,
                 clock: Callable[[], float] = time.monotonic, max_keys: int = 10_000):
        self.limit, self.window, self.clock, self.max_keys = limit, window, clock, max_keys
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, float]:
        """Record a hit if allowed. Returns (allowed, retry_after_seconds)."""
        if self.limit <= 0:
            return True, 0.0
        now = self.clock()
        with self._lock:
            q = self._hits.get(key)
            if q is None:
                if len(self._hits) >= self.max_keys:
                    self._evict(now)
                q = self._hits[key] = deque()
            cutoff = now - self.window
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= self.limit:
                return False, self.window - (now - q[0])
            q.append(now)
            return True, 0.0

    def _evict(self, now: float) -> None:
        cutoff = now - self.window
        for k in [k for k, q in self._hits.items() if not q or q[-1] <= cutoff]:
            del self._hits[k]
        while len(self._hits) >= self.max_keys:  # still full: drop the oldest-inserted key
            del self._hits[next(iter(self._hits))]


@lru_cache(maxsize=1)
def get_limiters() -> dict[str, SlidingWindowLimiter]:
    return {
        "recommend": SlidingWindowLimiter(settings.RATE_LIMIT_RECOMMEND_PER_MINUTE),
        "general": SlidingWindowLimiter(settings.RATE_LIMIT_GENERAL_PER_MINUTE),
        "llm": SlidingWindowLimiter(settings.LLM_MAX_CALLS_PER_MINUTE),
    }


def reset_limiters() -> None:
    """Re-read settings and clear all counters (used by tests)."""
    get_limiters.cache_clear()


def client_key(request: Request) -> str:
    hops = settings.TRUSTED_PROXY_HOPS
    if hops > 0:
        # Each trusted proxy appends the address it saw, so the entry `hops` from the right is
        # the real client; anything further left may have been forged by the client.
        parts = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()]
        if len(parts) >= hops:
            return parts[-hops]
    return request.client.host if request.client else "unknown"


def _enforce(name: str, request: Request) -> None:
    allowed, retry_after = get_limiters()[name].check(client_key(request))
    if not allowed:
        raise RateLimitError(retry_after)


def limit_recommend(request: Request) -> None:
    _enforce("recommend", request)


def limit_general(request: Request) -> None:
    _enforce("general", request)
