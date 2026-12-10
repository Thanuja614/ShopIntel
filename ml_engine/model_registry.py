"""Unified ML Model Registry, cross-model evaluation summary, and retraining trigger."""

import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from backend.core.cache import cache
from backend.db.models.intelligence import DataProcessingLog
from forecasting.sales_forecaster import run_sales_forecast
from ml_engine.churn_predictor import predict_customer_churn
from ml_engine.purchase_predictor import predict_customer_purchase_and_retention
from ml_engine.return_predictor import predict_product_return_rates


def get_model_registry_summary(db: Session, business_id: int) -> dict[str, Any]:
    """Evaluate and summarize all production ML models with real validation metrics."""
    forecast = run_sales_forecast(db, business_id, horizon_days=30, persist=False)
    churn = predict_customer_churn(db, business_id)
    purchase = predict_customer_purchase_and_retention(db, business_id)
    returns_ml = predict_product_return_rates(db, business_id)

    models: list[dict[str, Any]] = [
        {
            "model_key": "sales_forecasting",
            "display_name": "Multi-Model Sales Forecaster",
            "algorithm": forecast.get("selected_model") or "N/A",
            "task": "Time-Series Regression",
            "status": forecast.get("status", "unknown"),
            "primary_metric_name": "Holdout MAPE",
            "primary_metric_value": f"{forecast.get('metrics', {}).get('mape_pct', 0)}%",
            "secondary_metric": f"Confidence {forecast.get('metrics', {}).get('confidence_score', 0)}%",
            "candidates": forecast.get("model_comparison", []),
        },
        {
            "model_key": "customer_churn",
            "display_name": "Customer Churn Risk Classifier",
            "algorithm": churn.get("model_metrics", {}).get("algorithm", "RandomForestClassifier"),
            "task": "Binary Classification",
            "status": churn.get("status", "unknown"),
            "primary_metric_name": "ROC-AUC",
            "primary_metric_value": str(churn.get("model_metrics", {}).get("roc_auc", 0)),
            "secondary_metric": f"Accuracy {churn.get('model_metrics', {}).get('accuracy', 0)}",
            "feature_importances": churn.get("model_metrics", {}).get("feature_importances", {}),
        },
        {
            "model_key": "repeat_purchase",
            "display_name": "Repeat Purchase & Loyalty Predictor",
            "algorithm": purchase.get("model_metrics", {}).get("algorithm", "GradientBoostingClassifier"),
            "task": "Binary Classification",
            "status": purchase.get("status", "unknown"),
            "primary_metric_name": "ROC-AUC",
            "primary_metric_value": str(purchase.get("model_metrics", {}).get("roc_auc", 0)),
            "secondary_metric": f"Accuracy {purchase.get('model_metrics', {}).get('accuracy', 0)}",
        },
        {
            "model_key": "sku_return_rate",
            "display_name": "Product Return Rate Estimator",
            "algorithm": returns_ml.get("model_metrics", {}).get("algorithm", "RandomForestRegressor"),
            "task": "Tabular Regression",
            "status": returns_ml.get("status", "unknown"),
            "primary_metric_name": "MAE (pct pts)",
            "primary_metric_value": str(returns_ml.get("model_metrics", {}).get("mae_pct_points", 0)),
            "secondary_metric": f"R² {returns_ml.get('model_metrics', {}).get('r2_score', 0)}",
            "feature_importances": returns_ml.get("model_metrics", {}).get("feature_importances", {}),
        },
    ]

    return {
        "evaluated_at": datetime.now(UTC).isoformat(),
        "total_models": len(models),
        "models": models,
    }


def retrain_all_models(
    db: Session,
    business_id: int,
    user_id: int | None = None,
) -> dict[str, Any]:
    """Invalidate ML caches, retrain all models on latest DB state, and log execution."""
    cleared = cache.clear_prefix(f"analytics:{business_id}:")
    summary = get_model_registry_summary(db, business_id)

    db.add(
        DataProcessingLog(
            business_id=business_id,
            user_id=user_id,
            action="ml_models_retrained",
            status="completed",
            records_processed=summary["total_models"],
            details_json=json.dumps({"cache_keys_cleared": cleared}),
        )
    )
    db.commit()
    return {**summary, "cache_keys_cleared": cleared}
