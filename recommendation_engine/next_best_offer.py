"""Personalized Customer Next-Best-Offer combining churn risk, LTV, and collaborative recommendations."""

from typing import Any

from sqlalchemy.orm import Session

from backend.core.exceptions import NotFoundError
from backend.db.models.commerce import Customer
from ml_engine.churn_predictor import predict_customer_churn
from recommendation_engine.recommender import get_recommendations


def get_customer_next_best_offer(db: Session, business_id: int, customer_id: int) -> dict[str, Any]:
    """Select an actionable offer strategy and SKU shortlist for an individual customer."""
    customer = (
        db.query(Customer)
        .filter(Customer.id == customer_id, Customer.business_id == business_id)
        .first()
    )
    if not customer:
        raise NotFoundError(f"Customer {customer_id} not found.")

    churn_res = predict_customer_churn(db, business_id)
    churn_entry = next(
        (p for p in churn_res.get("predictions", []) if p.get("customer_id") == customer_id),
        None,
    )
    churn_prob = float(churn_entry.get("churn_probability", 0.25)) if churn_entry else 0.25
    churn_risk = str(churn_entry.get("risk_tier") or churn_entry.get("risk_level") or "Low") if churn_entry else "Low"

    recs = get_recommendations(db, business_id, customer_id=customer_id, limit=4)
    recommended_skus = recs.get("personalized") or recs.get("trending_recommendations") or []

    if churn_risk == "High" or churn_prob >= 0.65:
        action_type = "Win-Back Offer"
        incentive_pct = 15.0
        rationale = f"High churn probability ({round(churn_prob * 100, 1)}%); deploy targeted reactivation voucher."
    elif churn_risk == "Medium" or churn_prob >= 0.4:
        action_type = "Retention Bundle"
        incentive_pct = 10.0
        rationale = f"Moderate churn risk ({round(churn_prob * 100, 1)}%); bundle complementary cross-sell SKUs."
    elif customer.lifetime_value >= 500 or (customer.segment_label or "").lower() in {"vip", "champions"}:
        action_type = "VIP Early-Access Cross-Sell"
        incentive_pct = 0.0
        rationale = "High lifetime value account; prioritize margin-preserving exclusive access over discounting."
    else:
        action_type = "Personalized Replenishment"
        incentive_pct = 5.0
        rationale = "Healthy retention trajectory; nudge repeat checkout with 5% loyalty incentive."

    return {
        "customer": {
            "customer_id": customer.id,
            "full_name": customer.full_name,
            "email": customer.email,
            "segment_label": customer.segment_label,
            "lifetime_value": round(float(customer.lifetime_value), 2),
            "total_orders": customer.total_orders,
            "churn_probability": round(churn_prob, 3),
            "churn_risk": churn_risk,
        },
        "offer": {
            "action_type": action_type,
            "recommended_discount_pct": incentive_pct,
            "channel": "Email + In-App",
            "rationale": rationale,
        },
        "recommended_products": recommended_skus,
    }
