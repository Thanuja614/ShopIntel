"""Tests for regional geography analytics endpoint."""

from fastapi.testclient import TestClient


def test_geography_analytics_endpoint(client: TestClient, analyst_headers: dict[str, str]) -> None:
    resp = client.get("/api/v1/analytics/geography", headers=analyst_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"]["total_countries"] >= 1
    assert body["summary"]["total_cities"] >= 1
    shares = sum(c["revenue_share_pct"] for c in body["countries"])
    assert 99.0 <= shares <= 101.0
    assert len(body["top_cities"]) >= 1
