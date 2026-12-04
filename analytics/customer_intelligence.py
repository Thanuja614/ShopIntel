"""Customer behavior analytics, RFM segmentation, K-Means clustering, retention, and CLV."""

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.commerce import Customer, CustomerInteraction, Order, OrderItem


def _assign_rfm_segment(r: int, f: int, m: int) -> str:
    """Map RFM 1-5 scores into actionable business customer segments."""
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 3:
        return "Loyal Customers"
    if r >= 4 and f <= 2:
        return "New / Promising"
    if r <= 2 and f >= 3:
        return "At Risk"
    if r <= 2 and f <= 2:
        return "Hibernating"
    return "Potential Loyalists"


def _score_series(series: pd.Series, ascending: bool = True) -> pd.Series:
    """Quantile-score a numeric series from 1 to 5 robustly even with ties."""
    if len(series) < 5 or series.nunique() < 2:
        return pd.Series([3] * len(series), index=series.index)
    ranked = series.rank(method="first", ascending=ascending)
    return pd.qcut(ranked, q=5, labels=[1, 2, 3, 4, 5]).astype(int)


def analyze_customers(db: Session, business_id: int) -> Dict[str, Any]:
    """Compute RFM analysis, smart K-Means clustering, CLV, retention, and preference analysis."""
    cache_key = f"analytics:{business_id}:customers"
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

    if not customers:
        return {
            "summary": {"total_customers": 0, "repeat_purchase_rate_pct": 0.0, "avg_clv": 0.0},
            "segments": [],
            "clusters": [],
            "retention_cohorts": [],
            "customers": [],
        }

    orders_by_cust: dict[int, list[Order]] = defaultdict(list)
    for o in orders:
        orders_by_cust[o.customer_id].append(o)

    inter_counts: dict[int, int] = defaultdict(int)
    for inter in interactions:
        inter_counts[inter.customer_id] += 1

    rows: List[Dict[str, Any]] = []
    for c in customers:
        c_orders = sorted(orders_by_cust.get(c.id, []), key=lambda x: x.ordered_at)
        freq = len(c_orders)
        monetary = float(sum(o.total_amount for o in c_orders))
        if c_orders:
            last_dt = c_orders[-1].ordered_at
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
            recency_days = max(0, (now - last_dt).days)
            first_dt = c_orders[0].ordered_at
            if first_dt.tzinfo is None:
                first_dt = first_dt.replace(tzinfo=timezone.utc)
            tenure_days = max(1, (now - first_dt).days)
        else:
            recency_days = 365
            tenure_days = 1

        # Category preference
        cat_spend: dict[str, float] = defaultdict(float)
        for o in c_orders:
            for item in o.items:
                if item.product and item.product.category:
                    cat_spend[item.product.category.name] += item.line_total
        top_cat = max(cat_spend.items(), key=lambda x: x[1])[0] if cat_spend else "General"

        # Projected 12-month CLV estimate
        aov = monetary / freq if freq > 0 else 0.0
        annual_freq = freq * (365.0 / max(tenure_days, 30))
        projected_clv = round(monetary + (aov * min(annual_freq, 12.0) * 0.65), 2)

        rows.append(
            {
                "customer_id": c.id,
                "external_id": c.external_id,
                "full_name": c.full_name,
                "email": c.email,
                "acquisition_channel": c.acquisition_channel,
                "recency_days": recency_days,
                "frequency": freq,
                "monetary": round(monetary, 2),
                "projected_clv": projected_clv,
                "interactions": inter_counts.get(c.id, 0),
                "top_category": top_cat,
                "is_synthetic": c.is_synthetic,
            }
        )

    df = pd.DataFrame(rows)
    df["r_score"] = _score_series(df["recency_days"], ascending=False)
    df["f_score"] = _score_series(df["frequency"], ascending=True)
    df["m_score"] = _score_series(df["monetary"], ascending=True)
    df["rfm_segment"] = [
        _assign_rfm_segment(int(r), int(f), int(m))
        for r, f, m in zip(df["r_score"], df["f_score"], df["m_score"])
    ]

    # Smart Customer Segmentation via K-Means
    n_clusters = min(4, len(df))
    if n_clusters >= 2:
        features = df[["recency_days", "frequency", "monetary", "interactions"]].fillna(0.0)
        scaled = StandardScaler().fit_transform(features)
        km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        df["cluster_id"] = km.fit_predict(scaled)
    else:
        df["cluster_id"] = 0

    # Persist segment labels back onto Customer rows
    seg_lookup = dict(zip(df["customer_id"], df["rfm_segment"]))
    for c in customers:
        if c.id in seg_lookup:
            c.segment_label = seg_lookup[c.id]
    db.commit()

    repeat_customers = int((df["frequency"] >= 2).sum())
    repeat_rate = round((repeat_customers / max(len(df), 1)) * 100.0, 2)

    seg_summary = (
        df.groupby("rfm_segment", as_index=False)
        .agg(
            customers=("customer_id", "count"),
            total_revenue=("monetary", "sum"),
            avg_clv=("projected_clv", "mean"),
            avg_frequency=("frequency", "mean"),
        )
        .sort_values("total_revenue", ascending=False)
    )
    segments = [
        {
            "segment": r["rfm_segment"],
            "customers": int(r["customers"]),
            "total_revenue": round(float(r["total_revenue"]), 2),
            "avg_clv": round(float(r["avg_clv"]), 2),
            "avg_frequency": round(float(r["avg_frequency"]), 2),
        }
        for _, r in seg_summary.iterrows()
    ]

    cluster_grp = df.groupby("cluster_id", as_index=False).agg(
        customers=("customer_id", "count"),
        avg_recency=("recency_days", "mean"),
        avg_frequency=("frequency", "mean"),
        avg_monetary=("monetary", "mean"),
    )
    clusters = [
        {
            "cluster": f"Smart Cluster {int(r['cluster_id']) + 1}",
            "customers": int(r["customers"]),
            "avg_recency_days": round(float(r["avg_recency"]), 1),
            "avg_frequency": round(float(r["avg_frequency"]), 2),
            "avg_spend": round(float(r["avg_monetary"]), 2),
        }
        for _, r in cluster_grp.iterrows()
    ]

    # Retention analysis by order count buckets
    retention = [
        {"cohort": "1+ Orders", "customers": int((df["frequency"] >= 1).sum())},
        {"cohort": "2+ Orders (Repeat)", "customers": int((df["frequency"] >= 2).sum())},
        {"cohort": "4+ Orders (Loyal)", "customers": int((df["frequency"] >= 4).sum())},
        {"cohort": "8+ Orders (VIP)", "customers": int((df["frequency"] >= 8).sum())},
    ]

    result = {
        "summary": {
            "total_customers": int(len(df)),
            "repeat_customers": repeat_customers,
            "repeat_purchase_rate_pct": repeat_rate,
            "avg_clv": round(float(df["projected_clv"].mean()), 2),
            "avg_frequency": round(float(df["frequency"].mean()), 2),
        },
        "segments": segments,
        "clusters": clusters,
        "retention_cohorts": retention,
        "customers": df.sort_values("monetary", ascending=False).head(150).to_dict(orient="records"),
    }
    cache.set(cache_key, result, ttl_seconds=120)
    return result


def get_customer_purchase_history(db: Session, business_id: int, customer_id: int) -> Dict[str, Any]:
    """Return detailed purchase history and behavior metrics for a single customer."""
    customer = (
        db.query(Customer)
        .filter(Customer.id == customer_id, Customer.business_id == business_id)
        .first()
    )
    if not customer:
        return {"error": "Customer not found"}

    orders = (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.product))
        .filter(Order.business_id == business_id, Order.customer_id == customer_id)
        .order_by(Order.ordered_at.desc())
        .all()
    )
    return {
        "customer": {
            "id": customer.id,
            "external_id": customer.external_id,
            "full_name": customer.full_name,
            "email": customer.email,
            "segment": customer.segment_label,
            "lifetime_value": customer.lifetime_value,
            "total_orders": customer.total_orders,
        },
        "orders": [
            {
                "order_number": o.order_number,
                "ordered_at": o.ordered_at,
                "total_amount": o.total_amount,
                "channel": o.channel,
                "items": [
                    {
                        "product_name": i.product.name if i.product else f"SKU #{i.product_id}",
                        "quantity": i.quantity,
                        "line_total": i.line_total,
                    }
                    for i in o.items
                ],
            }
            for o in orders
        ],
    }

