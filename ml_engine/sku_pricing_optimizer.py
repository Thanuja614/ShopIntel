"""Single-SKU price elasticity optimization modeling gross profit across price points."""

from typing import Any

import numpy as np
from sqlalchemy.orm import Session

from backend.core.exceptions import NotFoundError
from backend.db.models.catalog import Product
from backend.db.models.commerce import Order, OrderItem
from backend.db.models.intelligence import CompetitorProduct


def optimize_sku_price(
    db: Session,
    business_id: int,
    product_id: int,
    price_elasticity: float = -1.4,
) -> dict[str, Any]:
    """Simulate unit demand, revenue, and gross profit across price deltas (-20% to +25%) for a single SKU."""
    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.business_id == business_id)
        .first()
    )
    if not product:
        raise NotFoundError(f"Product {product_id} not found.")

    items = (
        db.query(OrderItem)
        .join(Order, OrderItem.order_id == Order.id)
        .filter(Order.business_id == business_id, OrderItem.product_id == product_id)
        .all()
    )
    baseline_units = max(sum(int(i.quantity) for i in items), 12)
    base_price = float(product.unit_price)
    cost_price = float(product.cost_price)

    comp_rows = (
        db.query(CompetitorProduct)
        .filter(CompetitorProduct.business_id == business_id, CompetitorProduct.product_id == product_id)
        .all()
    )
    competitor_avg = (
        round(float(np.mean([float(c.promo_price or c.competitor_price) for c in comp_rows])), 2)
        if comp_rows
        else None
    )

    curve: list[dict[str, Any]] = []
    for delta_pct in range(-20, 30, 5):
        candidate_price = round(max(cost_price * 1.05, base_price * (1.0 + delta_pct / 100.0)), 2)
        rel_delta = (candidate_price - base_price) / max(base_price, 0.01)
        demand_mult = max(0.25, 1.0 + price_elasticity * rel_delta)
        proj_units = max(1, round(baseline_units * demand_mult))
        proj_rev = round(proj_units * candidate_price, 2)
        proj_profit = round(proj_units * (candidate_price - cost_price), 2)
        margin_pct = round(((candidate_price - cost_price) / max(candidate_price, 0.01)) * 100.0, 2)
        curve.append(
            {
                "price_delta_pct": delta_pct,
                "candidate_price": candidate_price,
                "projected_units": proj_units,
                "projected_revenue": proj_rev,
                "projected_profit": proj_profit,
                "margin_pct": margin_pct,
            }
        )

    best = max(curve, key=lambda row: row["projected_profit"])
    current_row = next((row for row in curve if row["price_delta_pct"] == 0), curve[0])

    return {
        "product": {
            "product_id": product.id,
            "sku": product.sku,
            "name": product.name,
            "current_price": base_price,
            "cost_price": cost_price,
            "historical_units": baseline_units,
            "competitor_avg_price": competitor_avg,
        },
        "assumptions": {
            "price_elasticity": price_elasticity,
            "minimum_floor_rule": "Candidate prices stay >= 105% of unit cost.",
        },
        "recommendation": {
            "optimal_price": best["candidate_price"],
            "price_delta_pct": best["price_delta_pct"],
            "expected_profit": best["projected_profit"],
            "profit_uplift": round(best["projected_profit"] - current_row["projected_profit"], 2),
            "expected_margin_pct": best["margin_pct"],
        },
        "scenario_curve": curve,
    }
