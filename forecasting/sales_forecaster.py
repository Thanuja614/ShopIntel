"""Multi-model sales forecasting engine comparing Ridge, RandomForest, GradientBoosting, and XGBoost."""

from datetime import timedelta
import json
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error, root_mean_squared_error
from sqlalchemy.orm import Session
from xgboost import XGBRegressor

from backend.core.cache import cache
from backend.db.models.commerce import Order
from backend.db.models.intelligence import ForecastingResult


def _build_time_features(dates: pd.Series) -> pd.DataFrame:
    """Build deterministic calendar and Fourier seasonality features from dates."""
    day_index = (dates - dates.min()).dt.days.astype(float)
    dow = dates.dt.dayofweek.astype(float)
    dom = dates.dt.day.astype(float)
    doy = dates.dt.dayofyear.astype(float)
    return pd.DataFrame(
        {
            "trend_idx": day_index,
            "is_weekend": (dow >= 5).astype(float),
            "dow_sin": np.sin(2 * np.pi * dow / 7.0),
            "dow_cos": np.cos(2 * np.pi * dow / 7.0),
            "year_sin": np.sin(2 * np.pi * doy / 365.25),
            "year_cos": np.cos(2 * np.pi * doy / 365.25),
            "month_sin": np.sin(2 * np.pi * dom / 31.0),
            "month_cos": np.cos(2 * np.pi * dom / 31.0),
        }
    )


def _evaluate_candidates(
    X_train: pd.DataFrame,
    y_train: np.ndarray,
    X_val: pd.DataFrame,
    y_val: np.ndarray,
) -> Tuple[str, Any, List[Dict[str, Any]], float]:
    """Train 4 candidate models, evaluate on holdout window, and pick the lowest-RMSE model."""
    candidates: dict[str, Any] = {
        "Ridge Regression": Ridge(alpha=2.0),
        "Random Forest": RandomForestRegressor(n_estimators=120, max_depth=8, random_state=42),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=120, max_depth=4, random_state=42),
        "XGBoost": XGBRegressor(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.07,
            subsample=0.9,
            random_state=42,
            verbosity=0,
        ),
    }

    comparisons: List[Dict[str, Any]] = []
    best_name = "Ridge Regression"
    best_model = None
    best_rmse = float("inf")
    best_preds = np.zeros_like(y_val)

    for name, model in candidates.items():
        model.fit(X_train, y_train)
        preds = np.clip(model.predict(X_val), 0.0, None)
        mae = float(mean_absolute_error(y_val, preds))
        rmse = float(root_mean_squared_error(y_val, preds))
        safe_y = np.where(y_val > 1.0, y_val, 1.0)
        mape = float(mean_absolute_percentage_error(safe_y, preds) * 100.0)
        comparisons.append(
            {
                "model": name,
                "mae": round(mae, 2),
                "rmse": round(rmse, 2),
                "mape_pct": round(min(mape, 100.0), 2),
            }
        )
        if rmse < best_rmse:
            best_rmse = rmse
            best_name = name
            best_model = model
            best_preds = preds

    residual_std = float(np.std(y_val - best_preds)) if len(y_val) > 1 else 0.0
    comparisons.sort(key=lambda c: c["rmse"])
    return best_name, best_model, comparisons, residual_std


def run_sales_forecast(
    db: Session,
    business_id: int,
    horizon_days: int = 30,
    persist: bool = True,
) -> Dict[str, Any]:
    """Train & compare forecasting models on historical daily sales and generate multi-horizon predictions."""
    cache_key = f"analytics:{business_id}:forecast:{horizon_days}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    orders = db.query(Order).filter(Order.business_id == business_id).order_by(Order.ordered_at.asc()).all()
    if len(orders) < 14:
        return {
            "status": "insufficient_data",
            "message": "At least 14 historical orders are required for time-series forecasting.",
            "selected_model": None,
            "metrics": {},
            "model_comparison": [],
            "actual_vs_predicted": [],
            "daily_forecast": [],
            "weekly_forecast": [],
            "monthly_forecast": [],
            "quarterly_forecast": [],
        }

    df = pd.DataFrame(
        [{"date": pd.Timestamp(o.ordered_at).tz_localize(None).normalize(), "revenue": float(o.total_amount)} for o in orders]
    )
    daily = df.groupby("date", as_index=False)["revenue"].sum()
    full_range = pd.date_range(daily["date"].min(), daily["date"].max(), freq="D")
    daily = pd.DataFrame({"date": full_range}).merge(daily, on="date", how="left").fillna(0.0)

    X_all = _build_time_features(daily["date"])
    y_all = daily["revenue"].to_numpy(dtype=float)

    split_idx = max(int(len(daily) * 0.8), len(daily) - 30)
    split_idx = min(split_idx, len(daily) - 5)

    X_train, X_val = X_all.iloc[:split_idx], X_all.iloc[split_idx:]
    y_train, y_val = y_all[:split_idx], y_all[split_idx:]

    best_name, best_model, comparisons, residual_std = _evaluate_candidates(X_train, y_train, X_val, y_val)
    val_preds = np.clip(best_model.predict(X_val), 0.0, None)

    actual_vs_predicted = [
        {
            "date": daily["date"].iloc[split_idx + i].strftime("%Y-%m-%d"),
            "actual": round(float(y_val[i]), 2),
            "predicted": round(float(val_preds[i]), 2),
        }
        for i in range(len(y_val))
    ]

    # Refit best model on 100% of historical data for forward forecasting
    best_model.fit(X_all, y_all)
    last_date = daily["date"].max()
    future_dates = pd.Series(pd.date_range(last_date + timedelta(days=1), periods=max(horizon_days, 90), freq="D"))
    base_min = daily["date"].min()
    future_df = pd.DataFrame(
        {
            "trend_idx": (future_dates - base_min).dt.days.astype(float),
            "is_weekend": (future_dates.dt.dayofweek >= 5).astype(float),
            "dow_sin": np.sin(2 * np.pi * future_dates.dt.dayofweek.astype(float) / 7.0),
            "dow_cos": np.cos(2 * np.pi * future_dates.dt.dayofweek.astype(float) / 7.0),
            "year_sin": np.sin(2 * np.pi * future_dates.dt.dayofyear.astype(float) / 365.25),
            "year_cos": np.cos(2 * np.pi * future_dates.dt.dayofyear.astype(float) / 365.25),
            "month_sin": np.sin(2 * np.pi * future_dates.dt.day.astype(float) / 31.0),
            "month_cos": np.cos(2 * np.pi * future_dates.dt.day.astype(float) / 31.0),
        }
    )
    future_preds = np.clip(best_model.predict(future_df), 0.0, None)

    daily_forecast = [
        {
            "date": future_dates.iloc[i].strftime("%Y-%m-%d"),
            "predicted_revenue": round(float(future_preds[i]), 2),
            "lower_bound": round(max(0.0, float(future_preds[i]) - 1.28 * residual_std), 2),
            "upper_bound": round(float(future_preds[i]) + 1.28 * residual_std, 2),
        }
        for i in range(horizon_days)
    ]

    future_frame = pd.DataFrame({"date": future_dates, "predicted": future_preds})
    future_frame["week"] = future_frame["date"].dt.strftime("%Y-W%W")
    future_frame["month"] = future_frame["date"].dt.strftime("%Y-%m")

    weekly_forecast = [
        {"week": row["week"], "predicted_revenue": round(float(row["predicted"]), 2)}
        for _, row in future_frame.head(56).groupby("week", as_index=False)["predicted"].sum().iterrows()
    ]
    monthly_forecast = [
        {"month": row["month"], "predicted_revenue": round(float(row["predicted"]), 2)}
        for _, row in future_frame.groupby("month", as_index=False)["predicted"].sum().iterrows()
    ]
    quarterly_total = round(float(future_frame.head(90)["predicted"].sum()), 2)
    recent_90_actual = float(daily.tail(90)["revenue"].sum())
    projected_growth_pct = (
        round(((quarterly_total - recent_90_actual) / recent_90_actual) * 100.0, 2)
        if recent_90_actual > 0
        else 0.0
    )

    best_metrics = comparisons[0]
    confidence_score = round(max(45.0, min(98.0, 100.0 - best_metrics["mape_pct"] * 0.65)), 2)

    result = {
        "status": "ready",
        "selected_model": best_name,
        "metrics": {
            **best_metrics,
            "confidence_score": confidence_score,
            "projected_90d_revenue": quarterly_total,
            "projected_growth_pct": projected_growth_pct,
            "training_days": int(len(daily)),
        },
        "model_comparison": comparisons,
        "actual_vs_predicted": actual_vs_predicted,
        "daily_forecast": daily_forecast,
        "weekly_forecast": weekly_forecast,
        "monthly_forecast": monthly_forecast,
        "quarterly_forecast": [
            {"quarter": "Next 90 Days", "predicted_revenue": quarterly_total, "prior_90d_actual": round(recent_90_actual, 2)}
        ],
    }

    if persist:
        db.add(
            ForecastingResult(
                business_id=business_id,
                forecast_type="sales_revenue",
                horizon_days=horizon_days,
                selected_model=best_name,
                mae=best_metrics["mae"],
                rmse=best_metrics["rmse"],
                mape=best_metrics["mape_pct"],
                confidence_score=confidence_score,
                predictions_json=json.dumps(daily_forecast),
                comparison_json=json.dumps(comparisons),
            )
        )
        db.commit()

    cache.set(cache_key, result, ttl_seconds=180)
    return result

