"""Customer purchase prediction, loyalty scoring, retention score, and re-engagement engine."""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.commerce import Customer, CustomerInteraction, Order, OrderItem


def predict_customer_purchase_and_retention(db: Session, business_id: int) -> Dict[str, Any]:
    """Compute loyalty scores, repeat purchase probabilities (ML), retention scores, and win-back actions."""
    cache_key = f"analytics:{business_id}:purchase_retention"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    now = datetime.now(timezone.utc)
    customers = db.query(Customer).filter(Customer.business_id == business_id).all()
    orders = (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.product))
        .filter(Order.business_id == business_id)
        .all()
    )
    interactions = db.query(CustomerInteraction).filter(CustomerInteraction.business_id == business_id).all()

    if len(customers) < 10:
        return {"status": "insufficient_data", "model_metrics": {}, "customers": [], "high_value_vips": []}

    orders_by_c: dict[int, list[Order]] = defaultdict(list)
    for o in orders:
        orders_by_c[o.customer_id].append(o)

    inter_by_c: dict[int, int] = defaultdict(int)
    for it in interactions:
        inter_by_c[it.customer_id] += 1

    rows: List[Dict[str, Any]] = []
    for c in customers:
        c_orders = sorted(orders_by_c.get(c.id, []), key=lambda x: x.ordered_at)
        freq = len(c_orders)
        spend = float(sum(o.total_amount for o in c_orders))
        aov = spend / freq if freq > 0 else 0.0

        if c_orders:
            dts = [
                o.ordered_at.replace(tzinfo=timezone.utc) if o.ordered_at.tzinfo is None else o.ordered_at
                for o in c_orders
            ]
            recency_days = max(0, (now - dts[-1]).days)
            if len(dts) >= 2:
                gaps = [(dts[i] - dts[i - 1]).days for i in range(1, len(dts))]
                avg_gap_days = round(float(np.mean(gaps)), 1)
            else:
                avg_gap_days = 90.0
        else:
            recency_days = 365
            avg_gap_days = 180.0

        cat_counts: dict[str, int] = defaultdict(int)
        for o in c_orders:
            for item in o.items:
                if item.product and item.product.category:
                    cat_counts[item.product.category.name] += item.quantity
        preferred_cat = max(cat_counts.items(), key=lambda x: x[1])[0] if cat_counts else "General"

        # Loyalty score (0-100): frequency, spend, recency, interactions
        recency_pts = max(0.0, 35.0 * (1.0 - min(recency_days, 180) / 180.0))
        freq_pts = min(35.0, freq * 4.5)
        spend_pts = min(20.0, (spend / 1200.0) * 20.0)
        engage_pts = min(10.0, inter_by_c[c.id] * 2.0)
        loyalty_score = round(recency_pts + freq_pts + spend_pts + engage_pts, 1)

        # Retention score (0-100)
        retention_score = round(max(5.0, min(99.0, 100.0 - (recency_days / max(avg_gap_days, 20.0)) * 32.0 + freq * 2.5)), 1)

        # Target: is repeat active buyer (bought >= 2 times & active within 90 days)
        repeat_target = 1 if (freq >= 2 and recency_days <= 90) else 0

        rows.append(
            {
                "customer_id": c.id,
                "external_id": c.external_id,
                "full_name": c.full_name,
                "email": c.email,
                "segment": c.segment_label or "Unsegmented",
                "acquisition_channel": c.acquisition_channel,
                "preferred_category": preferred_cat,
                "frequency": freq,
                "total_spend": round(spend, 2),
                "aov": round(aov, 2),
                "recency_days": recency_days,
                "avg_days_between_orders": avg_gap_days,
                "interactions": inter_by_c[c.id],
                "loyalty_score": loyalty_score,
                "retention_score": retention_score,
                "repeat_target": repeat_target,
            }
        )

    df = pd.DataFrame(rows)
    feature_cols = ["frequency", "total_spend", "aov", "avg_days_between_orders", "interactions"]
    X = df[feature_cols].to_numpy(dtype=float)
    y = df["repeat_target"].to_numpy(dtype=int)

    acc = 0.0
    auc = 0.5
    if len(np.unique(y)) >= 2 and len(df) >= 20:
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
        clf = GradientBoostingClassifier(n_estimators=90, max_depth=3, random_state=42)
        clf.fit(X_train, y_train)
        preds = clf.predict(X_test)
        probs = clf.predict_proba(X_test)[:, 1]
        acc = round(float(accuracy_score(y_test, preds)), 3)
        if len(np.unique(y_test)) >= 2:
            auc = round(float(roc_auc_score(y_test, probs)), 3)
        clf.fit(X, y)
        repeat_probs = clf.predict_proba(X)[:, 1]
    else:
        repeat_probs = np.clip(df["loyalty_score"].to_numpy(dtype=float) / 100.0, 0.05, 0.95)

    df["repeat_purchase_probability"] = np.round(repeat_probs, 3)

    # Generate actionable re-engagement guidance per customer
    actions: List[str] = []
    for _, r in df.iterrows():
        if r["recency_days"] > 90 and r["total_spend"] >= 400:
            actions.append(f"VIP Win-Back: Offer 15% credit on {r['preferred_category']}")
        elif r["recency_days"] > 75:
            actions.append(f"Re-engage: Send {r['preferred_category']} restock alert")
        elif r["loyalty_score"] >= 75:
            actions.append("Retain: Enroll in early-access VIP tier")
        else:
            actions.append("Nurture: Cross-sell complementary bundle")
    df["reengagement_action"] = actions

    vip_threshold = float(df["total_spend"].quantile(0.8)) if len(df) >= 5 else 500.0
    high_value_vips = df[df["total_spend"] >= vip_threshold].sort_values("total_spend", ascending=False).head(15)
    inactive_customers = df[df["recency_days"] >= 90].sort_values("total_spend", ascending=False).head(25)

    result = {
        "status": "ready",
        "model_metrics": {
            "algorithm": "GradientBoostingClassifier",
            "accuracy": acc,
            "roc_auc": auc,
            "avg_loyalty_score": round(float(df["loyalty_score"].mean()), 1),
            "avg_retention_score": round(float(df["retention_score"].mean()), 1),
            "inactive_90d_count": int((df["recency_days"] >= 90).sum()),
            "vip_spend_threshold": round(vip_threshold, 2),
        },
        "customers": df.sort_values("loyalty_score", ascending=False).to_dict(orient="records"),
        "high_value_vips": high_value_vips.to_dict(orient="records"),
        "inactive_customers": inactive_customers.to_dict(orient="records"),
    }
    cache.set(cache_key, result, ttl_seconds=180)
    return result

