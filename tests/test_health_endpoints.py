"""Tests for liveness, readiness, and runtime diagnostic endpoints."""

from fastapi.testclient import TestClient


def test_readiness_and_runtime_metrics(client: TestClient) -> None:
    ready = client.get("/health/ready")
    assert ready.status_code == 200
    body = ready.json()
    assert body["status"] == "ready"
    assert body["database_connected"] is True
    assert body["businesses"] >= 1
    assert body["users"] >= 1

    metrics = client.get("/health/metrics")
    assert metrics.status_code == 200
    m = metrics.json()
    assert m["service"] == "shopintel-api"
    assert m["uptime_seconds"] >= 0.0
    assert m["cache_backend"] in {"memory", "redis"}
    assert m["document_store_backend"] in {"local_jsonl", "mongodb"}
