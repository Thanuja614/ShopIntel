"""Tests for supplier procurement & reorder cost analytics."""

from fastapi.testclient import TestClient


def test_supplier_procurement_queue(client: TestClient, analyst_headers: dict[str, str]) -> None:
    resp = client.get("/api/v1/analytics/suppliers", headers=analyst_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert "total_recommended_po_cost" in body["summary"]
    assert isinstance(body["procurement_queue"], list)
    for row in body["suppliers"]:
        assert "recommended_reorder_units" in row
        assert "estimated_po_cost" in row
        assert row["estimated_po_cost"] >= 0.0
