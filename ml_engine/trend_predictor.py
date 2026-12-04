"""Shopping trend prediction, seasonal index, category popularity, and emerging trend detection."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.catalog import Category, Product
from backend.db.models.commerce import Order, OrderItem


def predict_shopping_trends(db: Session, business_id: int) -> Dict[str, Any]:
    """Analyze historical seasonality, emerging products, category momentum, and festival/peak windows."""
    cache_key = f"analytics:{business_id}:trends"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    now = datetime.now(timezone.utc)
    recent_cutoff = now - timedelta(days=45)
    prior_cutoff = now - timedelta(days=90)

    orders = (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.product).joinedload(Product.category))
        .filter(Order.business_id == business_id)
        .all()
    )
    if not orders:
        return {
            "seasonal_trends": [],
            "emerging_products": [],
            "category_predictions": [],
            "peak_windows": [],
        }

    monthly_totals: dict[int, float] = defaultdict(float)
    monthly_counts: dict[int, int] = defaultdict(int)

    prod_recent: dict[int, int] = defaultdict(int)
    prod_prior: dict[int, int] = defaultdict(int)
    prod_weekly: dict[int, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    prod_meta: dict[int, dict[str, Any]] = {}

    cat_recent_rev: dict[str, float] = defaultdict(float)
    cat_prior_rev: dict[str, float] = defaultdict(float)

    for o in orders:
        dt = o.ordered_at.replace(tzinfo=timezone.utc) if o.ordered_at.tzinfo is None else o.ordered_at
        monthly_totals[dt.month] += float(o.total_amount)
        monthly_counts[dt.month] += 1
        week_idx = max(0, 11 - ((now - dt).days // 7))

        for item in o.items:
            p = item.product
            if not p:
                continue
            cat_name = p.category.name if p.category else "General"
            prod_meta[p.id] = {"product_id": p.id, "sku": p.sku, "name": p.name, "category": cat_name, "price": p.unit_price}

            if (now - dt).days <= 84:
                prod_weekly[p.id][week_idx] += item.quantity

            if dt >= recent_cutoff:
                prod_recent[p.id] += item.quantity
                cat_recent_rev[cat_name] += item.line_total
            elif dt >= prior_cutoff:
                prod_prior[p.id] += item.quantity
                cat_prior_rev[cat_name] += item.line_total

    avg_monthly_rev = float(np.mean(list(monthly_totals.values()))) if monthly_totals else 1.0
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    seasonal_trends: List[Dict[str, Any]] = []
    for m in range(1, 13):
        rev = monthly_totals.get(m, 0.0)
        idx = round(rev / max(avg_monthly_rev, 1.0), 2)
        seasonal_trends.append(
            {
                "month_num": m,
                "month": month_names[m - 1],
                "historical_revenue": round(rev, 2),
                "order_count": monthly_counts.get(m, 0),
                "seasonal_index": idx,
                "season_label": "Peak / Festival Surge" if idx >= 1.18 else ("Low Season" if idx <= 0.85 else "Baseline"),
            }
        )

    # Emerging product detection via recent-vs-prior lift + linear demand slope
    emerging_products: List[Dict[str, Any]] = []
    for pid, meta in prod_meta.items():
        recent_qty = prod_recent.get(pid, 0)
        prior_qty = prod_prior.get(pid, 0)
        lift_pct = round(((recent_qty - prior_qty) / max(prior_qty, 1)) * 100.0, 2)

        series = np.array([prod_weekly[pid].get(w, 0) for w in range(12)], dtype=float)
        x = np.arange(12).reshape(-1, 1)
        slope = float(LinearRegression().fit(x, series).coef_[0])
        predicted_next_30d_units = max(1, int(round((recent_qty / 45.0) * 30.0 * (1.0 + max(-0.3, min(0.5, slope * 0.1))))))

        trend_score = round(lift_pct * 0.5 + slope * 25.0 + recent_qty * 1.2, 2)
        emerging_products.append(
            {
                **meta,
                "recent_45d_units": recent_qty,
                "prior_45d_units": prior_qty,
                "demand_growth_pct": lift_pct,
                "weekly_velocity_slope": round(slope, 3),
                "predicted_next_30d_units": predicted_next_30d_units,
                "trend_score": trend_score,
                "trend_status": "Surging" if slope > 0.15 or lift_pct > 25 else ("Declining" if slope < -0.15 else "Steady"),
            }
        )

    emerging_products.sort(key=lambda x: x["trend_score"], reverse=True)

    # Category popularity prediction
    all_cats = set(cat_recent_rev.keys()) | set(cat_prior_rev.keys())
    category_predictions: List[Dict[str, Any]] = []
    for cat in all_cats:
        rec = cat_recent_rev.get(cat, 0.0)
        pri = cat_prior_rev.get(cat, 0.0)
        momentum_pct = round(((rec - pri) / max(pri, 1.0)) * 100.0, 2)
        projected_next_45d = round(rec * (1.0 + max(-0.25, min(0.4, momentum_pct / 200.0))), 2)
        category_predictions.append(
            {
                "category": cat,
                "recent_45d_revenue": round(rec, 2),
                "prior_45d_revenue": round(pri, 2),
                "momentum_pct": momentum_pct,
                "predicted_next_45d_revenue": projected_next_45d,
            }
        )
    category_predictions.sort(key=lambda x: x["predicted_next_45d_revenue"], reverse=True)

    peak_windows = sorted(seasonal_trends, key=lambda x: x["seasonal_index"], reverse=True)[:3]

    result = {
        "seasonal_trends": seasonal_trends,
        "emerging_products": emerging_products[:15],
        "category_predictions": category_predictions,
        "peak_windows": peak_windows,
    }
    cache.set(cache_key, result, ttl_seconds=180)
    return result

