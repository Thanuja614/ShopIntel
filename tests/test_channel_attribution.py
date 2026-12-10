"""Tests for channel attribution analytics endpoint."""

from fastapi.testclient import TestClient


def test_channel_attribution_endpoint(client: TestClient, analyst_headers: dict[str, str]) -> None:
    resp = client.get("/api/v1/analytics/channels", headers=analyst_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"]["total_channels"] >= 1
    assert body["summary"]["top_channel"] is not None
    shares = sum(ch["revenue_share_pct"] for ch in body["channels"])
    assert 99.0 <= shares <= 101.0
