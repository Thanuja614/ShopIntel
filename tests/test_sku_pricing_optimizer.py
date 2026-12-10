"""Tests for single-SKU price elasticity optimizer."""

from fastapi.testclient import TestClient


def test_optimize_sku_price_endpoint(client: TestClient, analyst_headers: dict[str, str]) -> None:
    prods = client.get("/api/v1/catalog/products?page_size=5", headers=analyst_headers).json()["items"]
    pid = prods[0]["id"]

    resp = client.post(
        "/api/v1/intelligence/optimize-sku-price",
        headers=analyst_headers,
        json={"product_id": pid, "price_elasticity": -1.3},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["product"]["product_id"] == pid
    assert len(body["scenario_curve"]) == 10
    assert body["recommendation"]["optimal_price"] >= body["product"]["cost_price"] * 1.05

    missing = client.post(
        "/api/v1/intelligence/optimize-sku-price",
        headers=analyst_headers,
        json={"product_id": 999999, "price_elasticity": -1.3},
    )
    assert missing.status_code == 404
