"""
Lightweight sliding-window rate limiter for auth & AI endpoints.
Uses client IP (honoring X-Forwarded-For behind Render proxy) with zero external dependencies.
"""
import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import HTTPException, Request, status

from app.core.config import settings


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int, window_seconds: int, scope: str):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.scope = scope
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _get_client_ip(self, request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    def check(self, request: Request) -> None:
        if not settings.RATE_LIMIT_ENABLED:
            return

        ip = self._get_client_ip(request)
        key = f"{self.scope}:{ip}"
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            q = self._hits[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (now - q[0])))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please wait a moment and try again.",
                    headers={"Retry-After": str(retry_after)},
                )
            q.append(now)


auth_rate_limiter = SlidingWindowRateLimiter(max_requests=25, window_seconds=60, scope="auth")
ai_rate_limiter = SlidingWindowRateLimiter(max_requests=30, window_seconds=60, scope="ai")


def rate_limit_auth(request: Request) -> None:
    auth_rate_limiter.check(request)


def rate_limit_ai(request: Request) -> None:
    ai_rate_limiter.check(request)
