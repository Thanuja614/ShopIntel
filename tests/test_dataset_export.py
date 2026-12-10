"""Tests for downloadable CSV dataset entity exports."""

from fastapi.testclient import TestClient


def test_export_products_customers_orders_csv(client: TestClient, analyst_headers: dict[str, str]) -> None:
    for entity, expected_col in [
        ("products", "sku,name,category"),
        ("customers", "external_id,full_name,email"),
        ("orders", "order_number,customer_id,status"),
    ]:
        resp = client.get(f"/api/v1/datasets/export/{entity}", headers=analyst_headers)
        assert resp.status_code == 200
        assert "text/csv" in resp.headers["content-type"]
        assert f"shopintel_{entity}.csv" in resp.headers["content-disposition"]
        first_line = resp.text.splitlines()[0]
        assert expected_col in first_line

    bad = client.get("/api/v1/datasets/export/unknown_table", headers=analyst_headers)
    assert bad.status_code == 422
