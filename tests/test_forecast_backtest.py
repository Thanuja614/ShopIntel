"""Tests for rolling expanding-window sales forecasting backtester."""

from fastapi.testclient import TestClient


def test_forecast_backtest_endpoint(client: TestClient, analyst_headers: dict[str, str]) -> None:
    resp = client.get("/api/v1/intelligence/forecast/backtest", headers=analyst_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ready"
    assert len(body["folds"]) == 2
    assert len(body["model_summary"]) == 4
    rmses = [m["avg_rmse"] for m in body["model_summary"]]
    assert rmses == sorted(rmses)
    assert body["best_overall_model"] == body["model_summary"][0]["model"]
