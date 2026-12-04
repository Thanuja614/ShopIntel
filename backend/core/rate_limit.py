"""Pure-ASGI sliding-window rate limiter middleware for API protection."""

from collections import defaultdict, deque
import json
import threading
import time
from typing import Deque, Dict

from starlette.types import ASGIApp, Receive, Scope, Send

from backend.core.config import get_settings


class RateLimitMiddleware:
    """Enforce per-client sliding-window request rate limits without BaseHTTPMiddleware overhead."""

    def __init__(self, app: ASGIApp, max_requests_per_minute: int | None = None) -> None:
        self.app = app
        settings = get_settings()
        self.limit = max_requests_per_minute or settings.rate_limit_per_minute
        self._lock = threading.Lock()
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        if path in {"/health", "/api/v1/health", "/docs", "/openapi.json"}:
            await self.app(scope, receive, send)
            return

        client = scope.get("client")
        client_ip = client[0] if client else "unknown"
        now = time.monotonic()
        cutoff = now - 60.0

        limited = False
        with self._lock:
            bucket = self._buckets[client_ip]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.limit:
                limited = True
            else:
                bucket.append(now)

        if limited:
            body = json.dumps(
                {
                    "error": {
                        "code": "rate_limit_exceeded",
                        "message": f"Rate limit exceeded ({self.limit} requests/min).",
                    }
                }
            ).encode("utf-8")
            await send(
                {
                    "type": "http.response.start",
                    "status": 429,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode("ascii")),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": body})
            return

        await self.app(scope, receive, send)
