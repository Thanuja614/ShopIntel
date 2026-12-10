"""Tests for category and supplier PATCH update endpoints."""

from fastapi.testclient import TestClient


def test_update_category_and_supplier_endpoints(client: TestClient, admin_headers: dict[str, str]) -> None:
    cat = client.post(
        "/api/v1/catalog/categories",
        headers=admin_headers,
        json={"name": "Smart Lighting", "description": "Connected LED hardware"},
    )
    assert cat.status_code == 201
    cat_id = cat.json()["id"]

    patched_cat = client.patch(
        f"/api/v1/catalog/categories/{cat_id}",
        headers=admin_headers,
        json={"name": "Connected Lighting", "description": "Commercial LED ecosystems"},
    )
    assert patched_cat.status_code == 200
    assert patched_cat.json()["slug"] == "connected-lighting"

    sup = client.post(
        "/api/v1/catalog/suppliers",
        headers=admin_headers,
        json={"name": "Nordic Supply Co", "lead_time_days": 9, "reliability_score": 0.91},
    )
    assert sup.status_code == 201
    sup_id = sup.json()["id"]

    patched_sup = client.patch(
        f"/api/v1/catalog/suppliers/{sup_id}",
        headers=admin_headers,
        json={"lead_time_days": 5, "reliability_score": 0.97},
    )
    assert patched_sup.status_code == 200
    assert patched_sup.json()["lead_time_days"] == 5
    assert patched_sup.json()["reliability_score"] == 0.97
