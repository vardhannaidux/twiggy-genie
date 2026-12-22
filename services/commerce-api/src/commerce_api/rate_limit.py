"""A small in-memory rate limiter for the endpoints that need no token.

Counts live in this process. That is enough for one instance; several would need
a shared store such as Redis.
"""

import time
from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock

from commerce_api.errors import ApiError

WINDOW_SECONDS = 60


class RateLimiter:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._lock = Lock()  # requests run in several threads
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int) -> None:
        """Allow `limit` calls per key in any 60 seconds."""
        now = self._clock()
        with self._lock:
            self._forget_old(now)
            hits = self._hits[key]
            allowed = len(hits) < limit
            if allowed:
                hits.append(now)
            oldest = hits[0]
        if not allowed:
            wait = int(WINDOW_SECONDS - (now - oldest)) + 1
            raise ApiError(
                429, "RATE_LIMITED", f"Too many requests. Try again in {wait} seconds.", {"retry_after": wait}
            )

    def _forget_old(self, now: float) -> None:
        """Also drops idle keys, so memory cannot grow without limit."""
        for key in list(self._hits):
            hits = self._hits[key]
            while hits and now - hits[0] >= WINDOW_SECONDS:
                hits.popleft()
            if not hits:
                del self._hits[key]
