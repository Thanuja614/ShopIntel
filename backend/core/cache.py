"""Caching abstraction backed by Redis with thread-safe in-memory TTL fallback."""

import json
import threading
import time
from typing import Any

from backend.core.config import get_settings
from backend.core.logging import logger


class CacheBackend:
    """Unified cache interface supporting Redis and local TTL memory cache."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._memory_store: dict[str, tuple[float | None, str]] = {}
        self._redis_client: Any = None
        settings = get_settings()
        if settings.redis_enabled:
            try:
                import redis

                client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_timeout=2)
                client.ping()
                self._redis_client = client
                logger.info("Connected to Redis cache at %s", settings.redis_url)
            except (ImportError, OSError, redis.exceptions.RedisError) as exc:
                logger.warning("Redis unavailable (%s); falling back to in-memory TTL cache.", exc)
                self._redis_client = None

    @property
    def backend_name(self) -> str:
        """Return active cache backend name."""
        return "redis" if self._redis_client is not None else "memory"

    def get(self, key: str) -> Any | None:
        """Retrieve JSON-deserialized value for a key if present and unexpired."""
        if self._redis_client is not None:
            raw = self._redis_client.get(key)
            return json.loads(raw) if raw is not None else None

        with self._lock:
            entry = self._memory_store.get(key)
            if entry is None:
                return None
            expires_at, payload = entry
            if expires_at is not None and time.monotonic() > expires_at:
                del self._memory_store[key]
                return None
            return json.loads(payload)

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        """Store JSON-serialized value with optional TTL in seconds."""
        payload = json.dumps(value, default=str)
        if self._redis_client is not None:
            self._redis_client.setex(key, ttl_seconds, payload)
            return

        expires_at = time.monotonic() + ttl_seconds if ttl_seconds > 0 else None
        with self._lock:
            self._memory_store[key] = (expires_at, payload)

    def delete(self, key: str) -> None:
        """Remove a key from cache."""
        if self._redis_client is not None:
            self._redis_client.delete(key)
            return
        with self._lock:
            self._memory_store.pop(key, None)

    def clear_prefix(self, prefix: str) -> int:
        """Invalidate all keys starting with prefix and return count removed."""
        if self._redis_client is not None:
            keys = list(self._redis_client.scan_iter(match=f"{prefix}*"))
            if keys:
                return int(self._redis_client.delete(*keys))
            return 0

        with self._lock:
            to_delete = [k for k in self._memory_store if k.startswith(prefix)]
            for k in to_delete:
                del self._memory_store[k]
            return len(to_delete)

    def stats(self) -> dict[str, Any]:
        """Return cache diagnostics."""
        if self._redis_client is not None:
            info = self._redis_client.info("memory")
            return {"backend": "redis", "used_memory_human": info.get("used_memory_human")}
        with self._lock:
            return {"backend": "memory", "keys": len(self._memory_store)}


cache = CacheBackend()

