"""Machine learning return rate prediction model per SKU."""

from collections import defaultdict
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.catalog import Product
from backend.db.models.commerce import Order, OrderItem


def predict_product_return_rates(db: Session, business_id: int) -> Dict[str, Any]:
    """Train RandomForestRegressor on SKU price/margin/discount/rating features to predict return risk."""
    cache_key = f"analytics:{business_id}:return_ml"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    products = (
        db.query(Product)
        .options(joinedload(Product.category))
        .filter(Product.business_id == business_id)
        .all()
    )
    items = (
        db.query(OrderItem)
        .join(Order, OrderItem.order_id == Order.id)
        .filter(Order.business_id == business_id)
        .all()
    )

    stats: dict[int, dict[str, float]] = defaultdict(
        lambda: {"units": 0.0, "returned": 0.0, "disc_sum": 0.0, "gross_sum": 0.0}
    )
    for it in items:
        s = stats[it.product_id]
        s["units"] += it.quantity
        s["gross_sum"] += it.unit_price * it.quantity
        s["disc_sum"] += it.discount_amount
        if it.is_returned:
            s["returned"] += it.quantity

    rows: List[Dict[str, Any]] = []
    for p in products:
        st = stats[p.id]
        units = st["units"]
        actual_rate = (st["returned"] / units) * 100.0 if units > 0 else 0.0
        disc_rate = (st["disc_sum"] / max(st["gross_sum"], 1.0)) * 100.0
        margin_pct = ((p.unit_price - p.cost_price) / max(p.unit_price, 0.01)) * 100.0
        rows.append(
            {
                "product_id": p.id,
                "sku": p.sku,
                "name": p.name,
                "category": p.category.name if p.category else "General",
                "unit_price": p.unit_price,
                "margin_pct": round(margin_pct, 2),
                "rating_avg": p.rating_avg,
                "discount_rate_pct": round(disc_rate, 2),
                "units_sold": int(units),
                "actual_return_rate_pct": round(actual_rate, 2),
            }
        )

    if len(rows) < 6:
        return {"status": "insufficient_data", "model_metrics": {}, "predictions": []}

    df = pd.DataFrame(rows)
    feature_cols = ["unit_price", "margin_pct", "rating_avg", "discount_rate_pct", "units_sold"]
    X = df[feature_cols].to_numpy(dtype=float)
    y = df["actual_return_rate_pct"].to_numpy(dtype=float)

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
    model = RandomForestRegressor(n_estimators=100, max_depth=5, random_state=42)
    model.fit(X_train, y_train)
    test_preds = np.clip(model.predict(X_test), 0.0, 100.0)
    mae = round(float(mean_absolute_error(y_test, test_preds)), 2)
    r2 = round(float(r2_score(y_test, test_preds)), 3) if len(y_test) >= 2 else 0.0

    model.fit(X, y)
    df["predicted_return_rate_pct"] = np.round(np.clip(model.predict(X), 0.0, 100.0), 2)
    df["risk_tier"] = np.where(
        df["predicted_return_rate_pct"] >= 8.0,
        "High",
        np.where(df["predicted_return_rate_pct"] >= 4.0, "Medium", "Low"),
    )
    importances = dict(zip(feature_cols, [round(float(v), 3) for v in model.feature_importances_]))

    result = {
        "status": "ready",
        "model_metrics": {
            "algorithm": "RandomForestRegressor",
            "mae_pct_points": mae,
            "r2_score": r2,
            "feature_importances": importances,
        },
        "predictions": df.sort_values("predicted_return_rate_pct", ascending=False).to_dict(orient="records"),
    }
    cache.set(cache_key, result, ttl_seconds=180)
    return result

