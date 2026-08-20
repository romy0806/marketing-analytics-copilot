from __future__ import annotations

import hashlib
import hmac
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request, status

from src.core.config import get_settings


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


async def require_api_key(x_api_key: str = Header(default="")) -> str:
    accepted = get_settings().api_keys
    if not x_api_key or not any(hmac.compare_digest(_digest(x_api_key), _digest(key)) for key in accepted):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
    return _digest(x_api_key)[:12]


class InMemoryRateLimiter:
    """Single-process limiter. Use Redis-backed enforcement for horizontally scaled production."""

    def __init__(self) -> None:
        self.requests: dict[str, deque[float]] = defaultdict(deque)

    async def enforce(self, request: Request) -> None:
        limit = get_settings().rate_limit_per_minute
        key = request.headers.get("x-api-key", request.client.host if request.client else "unknown")
        now = time.monotonic(); bucket = self.requests[_digest(key)]
        while bucket and bucket[0] < now - 60: bucket.popleft()
        if len(bucket) >= limit:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        bucket.append(now)


rate_limiter = InMemoryRateLimiter()
