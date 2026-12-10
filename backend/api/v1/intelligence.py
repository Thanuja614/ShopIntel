"""Machine learning forecasting, trend prediction, churn, recommendations, anomaly, and simulator endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, require_roles
from backend.db.models.auth import User
from backend.db.session import get_db
from forecasting.backtester import run_rolling_forecast_backtest
from forecasting.sales_forecaster import run_sales_forecast
from ml_engine.anomaly_and_simulator import (
    detect_sales_anomalies,
    generate_automated_insights,
    simulate_what_if_scenario,
)
from ml_engine.churn_predictor import predict_customer_churn
from ml_engine.model_registry import get_model_registry_summary, retrain_all_models
from ml_engine.purchase_predictor import predict_customer_purchase_and_retention
from ml_engine.return_predictor import predict_product_return_rates
from ml_engine.sku_pricing_optimizer import optimize_sku_price
from ml_engine.trend_predictor import predict_shopping_trends
from recommendation_engine.next_best_offer import get_customer_next_best_offer
from recommendation_engine.recommender import (
    compute_association_rules,
    get_recommendations,
)

router = APIRouter(prefix="/intelligence", tags=["ML & Predictive Intelligence"])


class WhatIfRequest(BaseModel):
    """Parameters for What-If business simulator."""

    price_change_pct: float = Field(default=0.0, ge=-40.0, le=50.0)
    discount_pct: float = Field(default=0.0, ge=0.0, le=60.0)
    marketing_budget_change_pct: float = Field(default=0.0, ge=-80.0, le=200.0)
    price_elasticity: float = Field(default=-1.35, ge=-4.0, le=-0.1)


class SkuPriceOptimizeRequest(BaseModel):
    """Single-SKU price optimization payload."""

    product_id: int
    price_elasticity: float = Field(default=-1.4, ge=-4.0, le=-0.1)


@router.get("/forecast")
def sales_forecast(
    horizon_days: int = Query(default=30, ge=7, le=90),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Run multi-model sales forecasting (Ridge, RandomForest, GradientBoosting, XGBoost)."""
    return run_sales_forecast(db, current_user.business_id or 1, horizon_days=horizon_days)


@router.get("/forecast/backtest")
def sales_forecast_backtest(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Evaluate forecasting candidates using rolling expanding-window cross-validation."""
    return run_rolling_forecast_backtest(db, current_user.business_id or 1)


@router.get("/trends")
def shopping_trends(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Predict seasonal trends, emerging products, and category popularity."""
    return predict_shopping_trends(db, current_user.business_id or 1)


@router.get("/churn")
def churn_prediction(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Predict customer churn probability and feature importances."""
    return predict_customer_churn(db, current_user.business_id or 1)


@router.get("/recommendations")
def product_recommendations(
    customer_id: int | None = Query(default=None),
    product_id: int | None = Query(default=None),
    limit: int = Query(default=8, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Generate personalized, similar, trending, and frequently-bought-together recommendations."""
    return get_recommendations(
        db,
        current_user.business_id or 1,
        customer_id=customer_id,
        product_id=product_id,
        limit=limit,
    )


@router.get("/association-rules")
def association_rules(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """Return mined product association rules (support, confidence, lift)."""
    return compute_association_rules(db, current_user.business_id or 1)


@router.get("/anomalies")
def sales_anomalies(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Detect daily sales revenue spikes and drops."""
    return detect_sales_anomalies(db, current_user.business_id or 1)


@router.post("/what-if")
def what_if_simulator(
    payload: WhatIfRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Simulate pricing, discount, and marketing budget scenarios."""
    return simulate_what_if_scenario(
        db,
        current_user.business_id or 1,
        price_change_pct=payload.price_change_pct,
        discount_pct=payload.discount_pct,
        marketing_budget_change_pct=payload.marketing_budget_change_pct,
        price_elasticity=payload.price_elasticity,
    )


@router.get("/insights")
def automated_insights(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """Generate automated executive insights from live analytics and ML models."""
    return generate_automated_insights(db, current_user.business_id or 1)


@router.get("/purchase-prediction")
def customer_purchase_and_retention(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Predict repeat purchase probability, loyalty score, retention score, and VIPs."""
    return predict_customer_purchase_and_retention(db, current_user.business_id or 1)


@router.get("/return-prediction")
def sku_return_prediction(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Predict expected product return rates using RandomForestRegressor."""
    return predict_product_return_rates(db, current_user.business_id or 1)


@router.get("/model-registry")
def model_registry(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return unified ML model evaluation registry and feature importances."""
    return get_model_registry_summary(db, current_user.business_id or 1)


@router.post("/retrain")
def trigger_retrain(
    current_user: User = Depends(require_roles("admin", "business_owner", "analyst")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Clear ML cache and retrain all predictive models."""
    return retrain_all_models(db, current_user.business_id or 1, user_id=current_user.id)


@router.post("/optimize-sku-price")
def optimize_single_sku_price(
    payload: SkuPriceOptimizeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Simulate gross profit and margin curve across candidate prices for a SKU."""
    return optimize_sku_price(
        db,
        current_user.business_id or 1,
        product_id=payload.product_id,
        price_elasticity=payload.price_elasticity,
    )


@router.get("/next-best-offer/{customer_id}")
def customer_next_best_offer(
    customer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Generate personalized Next-Best-Offer action and SKU shortlist for a customer."""
    return get_customer_next_best_offer(db, current_user.business_id or 1, customer_id)

