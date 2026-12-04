"""Shared pytest fixtures using an isolated temporary SQLite database and ASGI HTTP client."""

import asyncio
import os
from pathlib import Path
import tempfile
from typing import Any

_TMP_DIR = Path(tempfile.mkdtemp(prefix="shopintel_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DIR / 'test_shopintel.db'}"
os.environ["DATA_DIR"] = str(_TMP_DIR / "data")
os.environ["UPLOAD_DIR"] = str(_TMP_DIR / "uploads")
os.environ["EXPORT_DIR"] = str(_TMP_DIR / "exports")
os.environ["REDIS_ENABLED"] = "false"
os.environ["MONGO_ENABLED"] = "false"
os.environ["RATE_LIMIT_PER_MINUTE"] = "1000"

import httpx
import pytest

from backend.core.config import get_settings

get_settings.cache_clear()

from backend.db.base import Base
from backend.db.session import SessionLocal, engine
from backend.main import app
from database.seed import seed_default_accounts, seed_synthetic_dataset


class ASGITestClient:
    """Synchronous wrapper over httpx.AsyncClient + ASGITransport (avoids Windows socketpair stalls)."""

    def __init__(self, asgi_app: Any) -> None:
        self._app = asgi_app

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        async def _call() -> httpx.Response:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self._app),
                base_url="http://testserver",
            ) as async_client:
                return await async_client.request(method, url, **kwargs)

        return asyncio.run(_call())

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def patch(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("PATCH", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("DELETE", url, **kwargs)


@pytest.fixture(scope="session")
def client() -> ASGITestClient:
    """Create ASGI test client with seeded RBAC users and synthetic benchmark dataset."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        biz = seed_default_accounts(db)
        seed_synthetic_dataset(db, business_id=biz.id)
    finally:
        db.close()

    return ASGITestClient(app)


@pytest.fixture(scope="session")
def admin_headers(client: ASGITestClient) -> dict[str, str]:
    """Authenticate as demo admin and return Bearer headers."""
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@shopintel.io", "password": "Admin123!"},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def analyst_headers(client: ASGITestClient) -> dict[str, str]:
    """Authenticate as demo analyst and return Bearer headers."""
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "analyst@shopintel.io", "password": "Analyst123!"},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
