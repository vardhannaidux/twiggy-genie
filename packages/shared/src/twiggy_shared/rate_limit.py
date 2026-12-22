"""A small in-memory rate limiter.

Counts live in this process. That is enough for one instance; several would need
a shared store such as Redis.
"""

import time
from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock


class RateLimiter:
    def __init__(self, window_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        self._window = window_seconds
        self._clock = clock
        self._lock = Lock()  # requests run in several threads
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def retry_after(self, key: str, limit: int) -> int | None:
        """Count one call. Returns None if allowed, otherwise the seconds to wait."""
        now = self._clock()
        with self._lock:
            self._forget_old(now)
            hits = self._hits[key]
            if len(hits) < limit:
                hits.append(now)
                return None
            return int(self._window - (now - hits[0])) + 1

    def _forget_old(self, now: float) -> None:
        """Also drops idle keys, so memory cannot grow without limit."""
        for key in list(self._hits):
            hits = self._hits[key]
            while hits and now - hits[0] >= self._window:
                hits.popleft()
            if not hits:
                del self._hits[key]
