"""Tests for Customer Next-Best-Offer recommendation endpoint."""

from fastapi.testclient import TestClient


def test_next_best_offer_endpoint(client: TestClient, analyst_headers: dict[str, str]) -> None:
    churn = client.get("/api/v1/intelligence/churn", headers=analyst_headers).json()
    preds = churn.get("predictions", [])
    cid = preds[0]["customer_id"] if preds else (
        client.get("/api/v1/commerce/customers?page_size=5", headers=analyst_headers).json()["items"][0]["id"]
    )

    resp = client.get(f"/api/v1/intelligence/next-best-offer/{cid}", headers=analyst_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["customer"]["customer_id"] == cid
    assert body["offer"]["action_type"] in {
        "Win-Back Offer",
        "Retention Bundle",
        "VIP Early-Access Cross-Sell",
        "Personalized Replenishment",
    }
    assert isinstance(body["recommended_products"], list)

    missing = client.get("/api/v1/intelligence/next-best-offer/999999", headers=analyst_headers)
    assert missing.status_code == 404
