"""Integration tests for Competitor Intelligence, Pricing, Lifecycle, Returns ML, Suppliers, Purchase Prediction, and BI Workspace."""

from fastapi.testclient import TestClient


def test_competitor_pricing_lifecycle_and_supplier_analytics(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    comp = client.get("/api/v1/analytics/competitors", headers=analyst_headers)
    assert comp.status_code == 200, comp.text
    comp_data = comp.json()
    assert comp_data["summary"]["tracked_listings"] >= 50
    assert comp_data["summary"]["competitors_count"] >= 3
    assert len(comp_data["category_comparison"]) >= 4

    # Add a custom competitor listing
    add_comp = client.post(
        "/api/v1/analytics/competitors",
        headers=analyst_headers,
        json={
            "competitor_name": "RivalDirect",
            "competitor_sku": "RIV-9001",
            "product_name": "Rival ANC Headphones",
            "category_name": "Electronics",
            "competitor_price": 169.0,
            "rating_avg": 4.3,
        },
    )
    assert add_comp.status_code == 201, add_comp.text

    pricing = client.get("/api/v1/analytics/pricing", headers=analyst_headers)
    assert pricing.status_code == 200, pricing.text
    assert len(pricing.json()["discount_effectiveness"]) == 3
    assert len(pricing.json()["sku_pricing"]) >= 30
    assert len(pricing.json()["price_history"]) >= 10

    lifecycle = client.get("/api/v1/analytics/lifecycle", headers=analyst_headers)
    assert lifecycle.status_code == 200, lifecycle.text
    assert len(lifecycle.json()["stage_breakdown"]) == 4
    assert len(lifecycle.json()["products"]) >= 30

    suppliers = client.get("/api/v1/analytics/suppliers", headers=analyst_headers)
    assert suppliers.status_code == 200, suppliers.text
    assert suppliers.json()["summary"]["total_suppliers"] >= 5


def test_returns_ml_purchase_prediction_and_bi_workspace(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    ret = client.get("/api/v1/analytics/returns", headers=analyst_headers)
    assert ret.status_code == 200, ret.text
    assert ret.json()["summary"]["total_units_sold"] > 0

    ret_ml = client.get("/api/v1/intelligence/return-prediction", headers=analyst_headers)
    assert ret_ml.status_code == 200, ret_ml.text
    assert ret_ml.json()["model_metrics"]["algorithm"] == "RandomForestRegressor"
    assert len(ret_ml.json()["predictions"]) >= 20

    purch_ml = client.get("/api/v1/intelligence/purchase-prediction", headers=analyst_headers)
    assert purch_ml.status_code == 200, purch_ml.text
    assert purch_ml.json()["model_metrics"]["algorithm"] == "GradientBoostingClassifier"
    assert len(purch_ml.json()["high_value_vips"]) > 0

    kpi = client.get("/api/v1/bi/kpi-comparison?days=60", headers=analyst_headers)
    assert kpi.status_code == 200, kpi.text
    assert len(kpi.json()["metrics"]) >= 10

    # Create and delete saved BI view
    saved = client.post(
        "/api/v1/bi/views",
        headers=analyst_headers,
        json={
            "name": "Test Custom BI View",
            "module_key": "bi_workspace",
            "filters": {"days": 30},
            "kpis": ["total_revenue", "return_rate_pct"],
        },
    )
    assert saved.status_code == 201, saved.text
    view_id = saved.json()["id"]

    views = client.get("/api/v1/bi/views", headers=analyst_headers)
    assert views.status_code == 200
    assert any(v["id"] == view_id for v in views.json())

    deleted = client.delete(f"/api/v1/bi/views/{view_id}", headers=analyst_headers)
    assert deleted.status_code == 200

    logs = client.get("/api/v1/datasets/logs", headers=analyst_headers)
    assert logs.status_code == 200
    assert len(logs.json()) >= 1

