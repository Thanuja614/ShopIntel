"""Analytics engine, forecasting, trend prediction, churn, recommendations, anomaly, and simulator tests."""

from fastapi.testclient import TestClient


def test_business_and_behavioral_analytics_endpoints(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    dash = client.get("/api/v1/analytics/dashboard", headers=analyst_headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_orders"] > 100
    assert len(dash.json()["monthly_sales"]) >= 6

    comp = client.get("/api/v1/analytics/comparison?days=30", headers=analyst_headers)
    assert comp.status_code == 200
    assert "deltas_pct" in comp.json()

    cust = client.get("/api/v1/analytics/customers", headers=analyst_headers)
    assert cust.status_code == 200
    assert len(cust.json()["segments"]) >= 2
    assert len(cust.json()["clusters"]) >= 2

    prods = client.get("/api/v1/analytics/products", headers=analyst_headers)
    assert prods.status_code == 200
    assert len(prods.json()["best_selling"]) >= 5

    funnel = client.get("/api/v1/analytics/cart-funnel", headers=analyst_headers)
    assert funnel.status_code == 200
    assert funnel.json()["summary"]["total_carts"] > 0

    inv = client.get("/api/v1/analytics/inventory", headers=analyst_headers)
    assert inv.status_code == 200
    assert inv.json()["summary"]["total_skus"] >= 30

    mkt = client.get("/api/v1/analytics/marketing", headers=analyst_headers)
    assert mkt.status_code == 200
    assert len(mkt.json()["campaigns"]) >= 5


def test_ml_forecasting_trends_churn_recommendations_and_simulator(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    fc = client.get("/api/v1/intelligence/forecast?horizon_days=30", headers=analyst_headers)
    assert fc.status_code == 200, fc.text
    fc_data = fc.json()
    assert fc_data["status"] == "ready"
    assert len(fc_data["model_comparison"]) == 4
    assert len(fc_data["daily_forecast"]) == 30

    trends = client.get("/api/v1/intelligence/trends", headers=analyst_headers)
    assert trends.status_code == 200
    assert len(trends.json()["seasonal_trends"]) == 12
    assert len(trends.json()["emerging_products"]) > 0

    churn = client.get("/api/v1/intelligence/churn", headers=analyst_headers)
    assert churn.status_code == 200
    assert churn.json()["model_metrics"]["algorithm"] == "RandomForestClassifier"
    assert len(churn.json()["predictions"]) > 0

    recs = client.get("/api/v1/intelligence/recommendations?limit=5", headers=analyst_headers)
    assert recs.status_code == 200
    assert len(recs.json()["trending_recommendations"]) == 5
    assert len(recs.json()["frequently_bought_together"]) > 0

    anom = client.get("/api/v1/intelligence/anomalies", headers=analyst_headers)
    assert anom.status_code == 200
    assert anom.json()["summary"]["anomaly_count"] >= 1

    sim = client.post(
        "/api/v1/intelligence/what-if",
        headers=analyst_headers,
        json={"price_change_pct": -5.0, "discount_pct": 10.0, "marketing_budget_change_pct": 25.0},
    )
    assert sim.status_code == 200
    assert sim.json()["projected"]["revenue"] > 0

    insights = client.get("/api/v1/intelligence/insights", headers=analyst_headers)
    assert insights.status_code == 200
    assert len(insights.json()) >= 3

