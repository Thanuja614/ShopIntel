"""Tests for unified ML model registry and retraining endpoints."""

from tests.conftest import ASGITestClient


def test_model_registry_and_retrain_flow(
    client: ASGITestClient,
    analyst_headers: dict[str, str],
) -> None:
    reg = client.get("/api/v1/intelligence/model-registry", headers=analyst_headers)
    assert reg.status_code == 200, reg.text
    data = reg.json()
    assert data["total_models"] == 4
    keys = {m["model_key"] for m in data["models"]}
    assert keys == {"sales_forecasting", "customer_churn", "repeat_purchase", "sku_return_rate"}

    retrain = client.post("/api/v1/intelligence/retrain", headers=analyst_headers)
    assert retrain.status_code == 200, retrain.text
    assert retrain.json()["total_models"] == 4
