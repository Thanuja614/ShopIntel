"""Tests for BI KPI comparison builder, saved views lifecycle, and relational constraints."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from backend.db.models.catalog import Product
from backend.db.session import SessionLocal


def test_bi_kpi_builder_and_saved_views_crud(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    kpi_res = client.get(
        "/api/v1/bi/kpi-comparison?days=45",
        headers=analyst_headers,
    )
    assert kpi_res.status_code == 200
    body = kpi_res.json()
    assert body["filters"]["days"] == 45
    keys = {m["key"] for m in body["metrics"]}
    assert {"total_revenue", "gross_margin_pct", "avg_clv", "return_rate_pct"} <= keys

    created = client.post(
        "/api/v1/bi/views",
        headers=analyst_headers,
        json={
            "name": "Q4 Executive Pulse",
            "module_key": "bi_workspace",
            "description": "Margin and return focus view",
            "filters": {"days": 45},
            "kpis": ["total_revenue", "gross_margin_pct", "return_rate_pct"],
        },
    )
    assert created.status_code == 201
    view_id = created.json()["id"]

    listed = client.get("/api/v1/bi/views", headers=analyst_headers).json()
    assert any(v["id"] == view_id and v["name"] == "Q4 Executive Pulse" for v in listed)

    deleted = client.delete(f"/api/v1/bi/views/{view_id}", headers=analyst_headers)
    assert deleted.status_code == 200

    missing = client.delete(f"/api/v1/bi/views/{view_id}", headers=analyst_headers)
    assert missing.status_code == 404


def test_relational_foreign_key_constraint_enforced(client: TestClient) -> None:
    with SessionLocal() as db:
        orphan = Product(
            business_id=999999,
            category_id=999999,
            sku="ORPHAN-FK-TEST",
            name="Should Fail FK",
            unit_price=10.0,
            cost_price=5.0,
        )
        db.add(orphan)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
