"""Tests for analytics & ML pipeline latency benchmark script."""

from backend.db.session import SessionLocal
from scripts.benchmark_analytics import run_benchmark


def test_run_benchmark_measures_all_pipelines(client) -> None:
    with SessionLocal() as db:
        report = run_benchmark(db, business_id=1, cold_cache=True)
    assert report["business_id"] == 1
    assert report["total_elapsed_ms"] > 0.0
    names = {row["pipeline"] for row in report["benchmarks"]}
    assert {
        "business_dashboard",
        "customer_rfm_clusters",
        "regional_geography",
        "channel_attribution",
        "sales_forecast_30d",
        "forecast_rolling_backtest",
        "churn_classifier",
    } <= names
