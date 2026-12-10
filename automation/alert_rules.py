"""Configurable threshold alert rules evaluating live inventory, churn, returns, and cart abandonment."""

from typing import Any

from sqlalchemy.orm import Session

from analytics.business_analytics import get_cart_and_funnel_analytics, get_inventory_analytics
from analytics.returns_analytics import get_returns_and_refund_analytics
from backend.services.audit_service import create_notification
from ml_engine.churn_predictor import predict_customer_churn

DEFAULT_ALERT_RULES: list[dict[str, Any]] = [
    {
        "rule_key": "low_stock_skus",
        "name": "Low Stock SKU Count",
        "metric": "low_stock_count",
        "operator": ">=",
        "default_threshold": 1.0,
        "severity": "critical",
        "category": "inventory_alert",
    },
    {
        "rule_key": "high_churn_buyers",
        "name": "High Churn Risk Customers",
        "metric": "high_risk_count",
        "operator": ">=",
        "default_threshold": 5.0,
        "severity": "warning",
        "category": "churn_alert",
    },
    {
        "rule_key": "return_rate_spike",
        "name": "Catalog Return Rate %",
        "metric": "overall_return_rate_pct",
        "operator": ">=",
        "default_threshold": 4.0,
        "severity": "warning",
        "category": "returns_alert",
    },
    {
        "rule_key": "cart_abandonment_spike",
        "name": "Cart Abandonment Rate %",
        "metric": "abandonment_rate_pct",
        "operator": ">=",
        "default_threshold": 45.0,
        "severity": "info",
        "category": "funnel_alert",
    },
]


def evaluate_alert_rules(
    db: Session,
    business_id: int,
    thresholds: dict[str, float] | None = None,
    persist_notifications: bool = True,
) -> dict[str, Any]:
    """Evaluate business metrics against configured thresholds and optionally emit notifications."""
    custom = thresholds or {}
    inv = get_inventory_analytics(db, business_id)
    churn = predict_customer_churn(db, business_id)
    ret = get_returns_and_refund_analytics(db, business_id)
    funnel = get_cart_and_funnel_analytics(db, business_id)

    observed: dict[str, float] = {
        "low_stock_count": float(inv["summary"]["low_stock_count"]),
        "high_risk_count": float(churn.get("model_metrics", {}).get("high_risk_count", 0)),
        "overall_return_rate_pct": float(ret["summary"]["overall_return_rate_pct"]),
        "abandonment_rate_pct": float(funnel["summary"]["abandonment_rate_pct"]),
    }

    results: list[dict[str, Any]] = []
    triggered_count = 0

    for rule in DEFAULT_ALERT_RULES:
        key = rule["rule_key"]
        threshold = float(custom.get(key, rule["default_threshold"]))
        val = observed[rule["metric"]]
        triggered = val >= threshold
        if triggered:
            triggered_count += 1
            if persist_notifications:
                create_notification(
                    db,
                    business_id=business_id,
                    category=rule["category"],
                    severity=rule["severity"],
                    title=f"Rule Triggered: {rule['name']}",
                    message=f"Observed {val:.2f} exceeded threshold {threshold:.2f}.",
                )
        results.append(
            {
                "rule_key": key,
                "name": rule["name"],
                "observed_value": round(val, 2),
                "threshold": threshold,
                "severity": rule["severity"],
                "triggered": triggered,
            }
        )

    if persist_notifications and triggered_count > 0:
        db.commit()

    return {
        "rules_evaluated": len(results),
        "triggered_count": triggered_count,
        "results": results,
    }
