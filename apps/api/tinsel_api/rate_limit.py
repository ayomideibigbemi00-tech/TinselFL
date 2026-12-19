"""Lightweight in-memory sliding-window rate limiter for mutating API routes.

Protects the single-worker tester deployment against accidental request loops,
invite-code brute-forcing, and school-application spamming without adding
external infrastructure. Configure with ``TINSEL_RATE_LIMIT_PER_MINUTE``
(default 120 POSTs/min per client; set ``0`` to disable).

Callers are told apart by who they really are: a signed-in caller is counted
by their verified account, whatever headers they send, so a signed-in user
cannot escape their limit by changing a header. Callers that are not signed in
(the content worker and backup jobs, which use their own tokens, or anyone
sending a bad token) are counted by their token or, without one, their
address.
"""

import hashlib
import os
import threading
import time
from collections import defaultdict, deque

from tinsel_api.auth import (
    DEVELOPMENT,
    AuthenticationError,
    DevelopmentVerifier,
    auth_mode,
    clerk_verifier,
)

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


def caller_key(
    authorization: str | None,
    dev_user: str | None,
    client_host: str | None,
) -> str:
    """Return the bucket key for one request (see the module docstring)."""

    try:
        if auth_mode() == DEVELOPMENT:
            identity = DevelopmentVerifier().verify(dev_user)
        else:
            identity = clerk_verifier().verify(authorization)
    except AuthenticationError:
        pass
    else:
        return f"user:{identity.provider}:{identity.subject}"

    if authorization:
        digest = hashlib.sha256(authorization.encode()).hexdigest()[:32]
        return f"token:{digest}"

    return f"ip:{client_host or 'unknown'}"


# Sweep out idle buckets after this many checks, so memory stays bounded.
SWEEP_EVERY = 1000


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
        self._checks = 0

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
            self._checks += 1
            if self._checks % SWEEP_EVERY == 0:
                self._sweep(cutoff)

            bucket = self._buckets[bucket_key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= limit:
                retry_after = max(1, int(bucket[0] + self.window_seconds - ts) + 1)
                return retry_after

            bucket.append(ts)
            return None

    def _sweep(self, cutoff: float) -> None:
        """Drop buckets with no requests inside the window (lock held)."""

        idle = [
            key
            for key, bucket in self._buckets.items()
            if not bucket or bucket[-1] <= cutoff
        ]
        for key in idle:
            del self._buckets[key]
