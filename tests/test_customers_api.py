"""Tests for customer detail and profile update API endpoints."""

from fastapi.testclient import TestClient


def test_get_and_update_customer_lifecycle(client: TestClient, admin_headers: dict[str, str]) -> None:
    created = client.post(
        "/api/v1/commerce/customers",
        headers=admin_headers,
        json={
            "external_id": "CUST-TEST-20",
            "full_name": "Elena Vance",
            "email": "elena.vance@example.com",
            "city": "Austin",
            "country": "US",
        },
    )
    assert created.status_code == 201
    cid = created.json()["id"]

    fetched = client.get(f"/api/v1/commerce/customers/{cid}", headers=admin_headers)
    assert fetched.status_code == 200
    assert fetched.json()["email"] == "elena.vance@example.com"

    updated = client.patch(
        f"/api/v1/commerce/customers/{cid}",
        headers=admin_headers,
        json={"city": "Seattle", "segment_label": "VIP"},
    )
    assert updated.status_code == 200
    assert updated.json()["city"] == "Seattle"
    assert updated.json()["segment_label"] == "VIP"

    missing = client.get("/api/v1/commerce/customers/999999", headers=admin_headers)
    assert missing.status_code == 404
