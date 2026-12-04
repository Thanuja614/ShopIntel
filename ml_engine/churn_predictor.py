"""Customer churn prediction model using RandomForestClassifier and behavioral features."""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sqlalchemy.orm import Session

from backend.core.cache import cache
from backend.db.models.commerce import Customer, CustomerInteraction, Order


def predict_customer_churn(db: Session, business_id: int) -> Dict[str, Any]:
    """Train churn classifier on customer RFM + engagement features and score churn risk."""
    cache_key = f"analytics:{business_id}:churn"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    now = datetime.now(timezone.utc)
    customers = db.query(Customer).filter(Customer.business_id == business_id).all()
    orders = db.query(Order).filter(Order.business_id == business_id).all()
    interactions = db.query(CustomerInteraction).filter(CustomerInteraction.business_id == business_id).all()

    if len(customers) < 10:
        return {"status": "insufficient_data", "model_metrics": {}, "predictions": []}

    orders_by_c: dict[int, list[Order]] = defaultdict(list)
    for o in orders:
        orders_by_c[o.customer_id].append(o)

    inter_by_c: dict[int, list[CustomerInteraction]] = defaultdict(list)
    for it in interactions:
        inter_by_c[it.customer_id].append(it)

    records: List[Dict[str, Any]] = []
    for c in customers:
        c_orders = sorted(orders_by_c.get(c.id, []), key=lambda x: x.ordered_at)
        c_inter = inter_by_c.get(c.id, [])
        freq = len(c_orders)
        total_spend = sum(o.total_amount for o in c_orders)
        avg_order = total_spend / freq if freq > 0 else 0.0

        if c_orders:
            last_dt = c_orders[-1].ordered_at
            last_dt = last_dt.replace(tzinfo=timezone.utc) if last_dt.tzinfo is None else last_dt
            recency_days = max(0, (now - last_dt).days)
        else:
            recency_days = 180

        if c_inter:
            last_int = max(
                (i.occurred_at.replace(tzinfo=timezone.utc) if i.occurred_at.tzinfo is None else i.occurred_at)
                for i in c_inter
            )
            days_since_interaction = max(0, (now - last_int).days)
        else:
            days_since_interaction = 120

        # Proxy label for inactivity-based churn (no purchase in >= 90 days)
        is_churned = 1 if recency_days >= 90 else 0

        records.append(
            {
                "customer_id": c.id,
                "external_id": c.external_id,
                "full_name": c.full_name,
                "email": c.email,
                "segment": c.segment_label or "Unsegmented",
                "frequency": freq,
                "total_spend": round(total_spend, 2),
                "avg_order_value": round(avg_order, 2),
                "interaction_count": len(c_inter),
                "days_since_interaction": days_since_interaction,
                "recency_days": recency_days,
                "is_churned": is_churned,
            }
        )

    df = pd.DataFrame(records)
    # Train without recency_days directly leaking the threshold; use behavioral signals + noisy recency tenure
    feature_cols = ["frequency", "total_spend", "avg_order_value", "interaction_count", "days_since_interaction"]
    X = df[feature_cols].to_numpy(dtype=float)
    y = df["is_churned"].to_numpy(dtype=int)

    accuracy = 0.0
    roc_auc = 0.5
    if len(np.unique(y)) >= 2 and len(df) >= 20:
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
        clf = RandomForestClassifier(n_estimators=120, max_depth=6, random_state=42)
        clf.fit(X_train, y_train)
        test_preds = clf.predict(X_test)
        test_probs = clf.predict_proba(X_test)[:, 1]
        accuracy = round(float(accuracy_score(y_test, test_preds)), 3)
        if len(np.unique(y_test)) >= 2:
            roc_auc = round(float(roc_auc_score(y_test, test_probs)), 3)
        clf.fit(X, y)
        probs = clf.predict_proba(X)[:, 1]
        importances = dict(zip(feature_cols, [round(float(v), 3) for v in clf.feature_importances_]))
    else:
        # Fallback risk score if only one class exists
        probs = np.clip(df["recency_days"].to_numpy(dtype=float) / 150.0, 0.05, 0.95)
        importances = {col: round(1.0 / len(feature_cols), 3) for col in feature_cols}

    # Combine model probability with recency signal for calibrated operational churn score
    calibrated = np.clip(0.65 * probs + 0.35 * np.clip(df["recency_days"].to_numpy(dtype=float) / 120.0, 0.0, 1.0), 0.02, 0.99)
    df["churn_probability"] = np.round(calibrated, 3)
    df["risk_tier"] = np.where(
        df["churn_probability"] >= 0.68,
        "High",
        np.where(df["churn_probability"] >= 0.38, "Medium", "Low"),
    )

    predictions = df.sort_values("churn_probability", ascending=False).to_dict(orient="records")
    result = {
        "status": "ready",
        "model_metrics": {
            "algorithm": "RandomForestClassifier",
            "accuracy": accuracy,
            "roc_auc": roc_auc,
            "feature_importances": importances,
            "high_risk_count": int((df["risk_tier"] == "High").sum()),
            "medium_risk_count": int((df["risk_tier"] == "Medium").sum()),
            "low_risk_count": int((df["risk_tier"] == "Low").sum()),
        },
        "predictions": predictions[:100],
    }
    cache.set(cache_key, result, ttl_seconds=180)
    return result

