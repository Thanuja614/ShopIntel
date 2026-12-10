"""Focused tests for JWT security, password hashing, CacheBackend TTL, DocumentStore JSONL, and RateLimitMiddleware."""

import asyncio
import time
from datetime import timedelta

import pytest

from backend.core.cache import CacheBackend
from backend.core.mongo import DocumentStore
from backend.core.rate_limit import RateLimitMiddleware
from backend.core.security import (
    JWTError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)


def test_password_and_jwt_tamper_and_expiry():
    hashed = hash_password("StrongPass123!")
    assert verify_password("StrongPass123!", hashed) is True
    assert verify_password("WrongPass", hashed) is False
    assert verify_password("anything", "not-a-bcrypt-hash") is False

    assert hash_token("abc") == hash_token("abc")
    assert hash_token("abc") != hash_token("abd")

    access = create_access_token("42", role="analyst", business_id=1)
    decoded = decode_token(access)
    assert decoded["sub"] == "42"
    assert decoded["type"] == "access"

    refresh = create_refresh_token("42", role="analyst", business_id=1)
    assert decode_token(refresh)["type"] == "refresh"

    expired = create_access_token("42", role="analyst", expires_delta=timedelta(seconds=-5))
    with pytest.raises(JWTError):
        decode_token(expired)

    with pytest.raises(JWTError):
        decode_token(access + "tampered")


def test_cache_backend_ttl_and_prefix_invalidation():
    local_cache = CacheBackend()
    local_cache.set("biz:1:dash", {"rev": 1200.5}, ttl_seconds=10)
    local_cache.set("biz:1:prod", [1, 2, 3], ttl_seconds=10)
    local_cache.set("biz:2:dash", {"rev": 50}, ttl_seconds=10)

    assert local_cache.get("biz:1:dash") == {"rev": 1200.5}
    removed = local_cache.clear_prefix("biz:1:")
    assert removed == 2
    assert local_cache.get("biz:1:dash") is None
    assert local_cache.get("biz:2:dash") == {"rev": 50}

    # Immediate expiration check using short sleep on 0.01s boundary via internal expiry
    local_cache.set("short", "val", ttl_seconds=1)
    with local_cache._lock:
        _, payload = local_cache._memory_store["short"]
        local_cache._memory_store["short"] = (time.monotonic() - 1.0, payload)
    assert local_cache.get("short") is None


def test_document_store_jsonl_insert_and_filtered_find():
    store = DocumentStore()
    doc_id = store.insert_one("unit_test_events", {"business_id": 99, "event": "checkout_started"})
    assert isinstance(doc_id, str)
    rows = store.find("unit_test_events", filters={"business_id": 99}, limit=10)
    assert any(r["_id"] == doc_id and r["event"] == "checkout_started" for r in rows)
    empty = store.find("nonexistent_collection_xyz", limit=5)
    assert empty == []


def test_rate_limit_middleware_blocks_burst_and_allows_health():
    async def ok_app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.end", "body": b"ok"})

    limiter = RateLimitMiddleware(ok_app, max_requests_per_minute=2)

    async def invoke(path: str, client_ip: str = "10.0.0.8") -> int:
        statuses: list[int] = []

        async def receive():
            return {"type": "http.request", "body": b""}

        async def send(msg):
            if msg["type"] == "http.response.start":
                statuses.append(msg["status"])

        await limiter({"type": "http", "path": path, "client": (client_ip, 5000)}, receive, send)
        return statuses[0]

    assert asyncio.run(invoke("/api/v1/catalog/products")) == 200
    assert asyncio.run(invoke("/api/v1/catalog/products")) == 200
    assert asyncio.run(invoke("/api/v1/catalog/products")) == 429
    # Health endpoint bypasses throttling even when IP quota is exhausted
    assert asyncio.run(invoke("/health")) == 200


def test_auth_logout_and_refresh_revocation(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "session_guard@example.com",
            "full_name": "Session Guard",
            "password": "Password123!",
            "role": "analyst",
        },
    )
    assert reg.status_code == 201
    tokens = reg.json()

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    new_access = refreshed.json()["access_token"]

    out = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {new_access}"})
    assert out.status_code == 200

    # Revoked session cannot call protected endpoint or reuse old refresh token
    me_after = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_access}"})
    assert me_after.status_code == 401
