"""Tests for abandoned cart recovery opportunity analytics."""

from fastapi.testclient import TestClient


def test_cart_recovery_endpoint(client: TestClient, analyst_headers: dict[str, str]) -> None:
    resp = client.get("/api/v1/analytics/cart-recovery", headers=analyst_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"]["abandoned_carts"] >= 0
    assert body["summary"]["total_abandoned_value"] >= body["summary"]["stock_backed_recoverable_value"]
    assert isinstance(body["recovery_queue"], list)
    assert isinstance(body["top_abandoned_skus"], list)
    if body["recovery_queue"]:
        first = body["recovery_queue"][0]
        assert "projected_recovery_value" in first
        assert "suggested_incentive_pct" in first
