"""Lightweight in-memory sliding-window rate limiter for mutating API routes.

Protects the single-worker tester deployment against accidental request loops,
invite-code brute-forcing, and school-application spamming without adding
external infrastructure. Configure with ``TINSEL_RATE_LIMIT_PER_MINUTE``
(default 120 POSTs/min per client; set ``0`` to disable).
"""

import os
import threading
import time
from collections import defaultdict, deque

DEFAULT_POSTS_PER_MINUTE = 120
SENSITIVE_POSTS_PER_MINUTE = 30
WINDOW_SECONDS = 60.0

SENSITIVE_PATHS = frozenset(
    {
        "/api/v1/schools/apply",
        "/api/v1/me/invite-codes/redeem",
    }
)


def configured_rate_limit() -> int:
    """Return the configured per-minute POST limit (0 disables limiting)."""

    raw = os.getenv("TINSEL_RATE_LIMIT_PER_MINUTE", "").strip()
    if not raw:
        return DEFAULT_POSTS_PER_MINUTE
    limit = int(raw)
    if limit < 0:
        raise ValueError("TINSEL_RATE_LIMIT_PER_MINUTE cannot be negative")
    return limit


class SlidingWindowRateLimiter:
    """Thread-safe per-key sliding-window request counter."""

    def __init__(
        self,
        max_requests: int = DEFAULT_POSTS_PER_MINUTE,
        sensitive_max_requests: int = SENSITIVE_POSTS_PER_MINUTE,
        window_seconds: float = WINDOW_SECONDS,
    ) -> None:
        self.max_requests = max_requests
        self.sensitive_max_requests = min(sensitive_max_requests, max_requests)
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, path: str, now: float | None = None) -> int | None:
        """Record one request and return ``None`` if allowed, or retry-after seconds."""

        if self.max_requests <= 0:
            return None

        ts = time.monotonic() if now is None else now
        is_sensitive = path in SENSITIVE_PATHS
        limit = self.sensitive_max_requests if is_sensitive else self.max_requests
        bucket_key = f"{'s' if is_sensitive else 'g'}:{key}"
        cutoff = ts - self.window_seconds

        with self._lock:
            bucket = self._buckets[bucket_key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= limit:
                retry_after = max(1, int(bucket[0] + self.window_seconds - ts) + 1)
                return retry_after

            bucket.append(ts)
            return None
