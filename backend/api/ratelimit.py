import math
import time
from collections import deque

from fastapi import HTTPException, Request

from config import RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW_SECONDS

_MAX_TRACKED_CLIENTS = 10_000


class RateLimiter:
    """Sliding-window limiter, kept in memory per server process."""

    def __init__(self, limit: int, window_seconds: float):
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = {}

    def check(self, key: str):
        """Record a request. Returns seconds to wait if the client is over the limit."""
        now = time.monotonic()
        hits = self._hits.setdefault(key, deque())
        while hits and now - hits[0] >= self.window:
            hits.popleft()

        if len(hits) >= self.limit:
            return self.window - (now - hits[0])

        hits.append(now)
        if len(self._hits) > _MAX_TRACKED_CLIENTS:
            self._prune(now)
        return None

    def _prune(self, now: float):
        self._hits = {
            k: v for k, v in self._hits.items() if v and now - v[-1] < self.window
        }

    def reset(self):
        self._hits.clear()


limiter = RateLimiter(RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW_SECONDS)


# async so it runs on the event loop, which keeps the limiter free of locks.
async def rate_limit(request: Request):
    # Behind Cloud Run's proxy, run uvicorn with --proxy-headers so
    # request.client is the real client and not the proxy.
    client = request.client.host if request.client else "unknown"
    retry_after = limiter.check(client)
    if retry_after is not None:
        raise HTTPException(
            status_code=429,
            detail="Too many requests",
            headers={"Retry-After": str(math.ceil(retry_after))},
        )
