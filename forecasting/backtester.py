"""Rolling expanding-window time-series backtester across all 4 forecasting models."""

from collections import defaultdict
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from backend.core.cache import cache
from backend.db.models.commerce import Order
from forecasting.sales_forecaster import _build_time_features, _evaluate_candidates


def run_rolling_forecast_backtest(db: Session, business_id: int) -> dict[str, Any]:
    """Evaluate Ridge, RandomForest, GradientBoosting, and XGBoost across expanding validation folds."""
    cache_key = f"analytics:{business_id}:forecast_backtest"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    orders = db.query(Order).filter(Order.business_id == business_id).order_by(Order.ordered_at.asc()).all()
    if len(orders) < 20:
        return {"status": "insufficient_data", "folds": [], "model_summary": []}

    df = pd.DataFrame(
        [
            {"date": pd.Timestamp(o.ordered_at).tz_localize(None).normalize(), "revenue": float(o.total_amount)}
            for o in orders
        ]
    )
    daily = df.groupby("date", as_index=False)["revenue"].sum()
    full_range = pd.date_range(daily["date"].min(), daily["date"].max(), freq="D")
    daily = pd.DataFrame({"date": full_range}).merge(daily, on="date", how="left").fillna(0.0)

    if len(daily) < 20:
        return {"status": "insufficient_data", "folds": [], "model_summary": []}

    X_all = _build_time_features(daily["date"])
    y_all = daily["revenue"].to_numpy(dtype=float)

    cutoffs = [0.65, 0.80]
    folds: list[dict[str, Any]] = []
    agg_metrics: dict[str, dict[str, list[float]]] = defaultdict(lambda: {"rmse": [], "mae": [], "mape": []})

    for fold_idx, ratio in enumerate(cutoffs, start=1):
        split = max(int(len(daily) * ratio), 10)
        end_val = min(split + max(int(len(daily) * 0.15), 7), len(daily))
        if end_val <= split:
            continue

        best_name, _, comparisons, _ = _evaluate_candidates(
            X_all.iloc[:split],
            y_all[:split],
            X_all.iloc[split:end_val],
            y_all[split:end_val],
        )
        for c in comparisons:
            agg_metrics[c["model"]]["rmse"].append(c["rmse"])
            agg_metrics[c["model"]]["mae"].append(c["mae"])
            agg_metrics[c["model"]]["mape"].append(c["mape_pct"])

        folds.append(
            {
                "fold": fold_idx,
                "train_days": split,
                "val_days": end_val - split,
                "val_start": daily["date"].iloc[split].strftime("%Y-%m-%d"),
                "val_end": daily["date"].iloc[end_val - 1].strftime("%Y-%m-%d"),
                "winner": best_name,
                "candidates": comparisons,
            }
        )

    model_summary = [
        {
            "model": model_name,
            "avg_rmse": round(float(np.mean(vals["rmse"])), 2),
            "avg_mae": round(float(np.mean(vals["mae"])), 2),
            "avg_mape_pct": round(float(np.mean(vals["mape"])), 2),
            "folds_evaluated": len(vals["rmse"]),
        }
        for model_name, vals in agg_metrics.items()
    ]
    model_summary.sort(key=lambda m: m["avg_rmse"])

    result = {
        "status": "ready",
        "training_days": len(daily),
        "best_overall_model": model_summary[0]["model"] if model_summary else None,
        "folds": folds,
        "model_summary": model_summary,
    }
    cache.set(cache_key, result, ttl_seconds=180)
    return result
