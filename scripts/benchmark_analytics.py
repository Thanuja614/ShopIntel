"""Latency benchmark runner for ShopIntel analytics & ML forecasting pipelines."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from analytics.business_analytics import get_business_dashboard
from analytics.channel_attribution import get_channel_attribution_analytics
from analytics.customer_intelligence import analyze_customers
from analytics.regional_analytics import get_geography_analytics
from backend.core.cache import cache
from backend.db.session import SessionLocal
from forecasting.backtester import run_rolling_forecast_backtest
from forecasting.sales_forecaster import run_sales_forecast
from ml_engine.churn_predictor import predict_customer_churn


def run_benchmark(db: Session, business_id: int = 1, cold_cache: bool = True) -> dict[str, Any]:
    """Measure wall-clock execution latency in milliseconds across core analytics and ML pipelines."""
    if cold_cache:
        cache.clear_prefix(f"analytics:{business_id}:")

    tasks = [
        ("business_dashboard", lambda: get_business_dashboard(db, business_id)),
        ("customer_rfm_clusters", lambda: analyze_customers(db, business_id)),
        ("regional_geography", lambda: get_geography_analytics(db, business_id)),
        ("channel_attribution", lambda: get_channel_attribution_analytics(db, business_id)),
        ("sales_forecast_30d", lambda: run_sales_forecast(db, business_id, horizon_days=30, persist=False)),
        ("forecast_rolling_backtest", lambda: run_rolling_forecast_backtest(db, business_id)),
        ("churn_classifier", lambda: predict_customer_churn(db, business_id)),
    ]

    timings: list[dict[str, Any]] = []
    for name, fn in tasks:
        t0 = time.perf_counter()
        fn()
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        timings.append({"pipeline": name, "elapsed_ms": elapsed_ms})

    total_ms = round(sum(t["elapsed_ms"] for t in timings), 2)
    return {
        "business_id": business_id,
        "cold_cache": cold_cache,
        "total_elapsed_ms": total_ms,
        "benchmarks": timings,
    }


def main() -> int:
    """Execute analytics & ML benchmark against configured database and print JSON summary."""
    with SessionLocal() as db:
        result = run_benchmark(db, business_id=1, cold_cache=True)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
