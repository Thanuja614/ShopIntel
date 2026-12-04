"""Smart pricing analytics, discount effectiveness, price sensitivity, and price optimization scenarios."""

from collections import defaultdict
from typing import Any, Dict, List

import numpy as np
from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.catalog import Product, ProductPriceHistory
from backend.db.models.commerce import Order, OrderItem
from backend.db.models.intelligence import CompetitorProduct


def get_smart_pricing_analytics(db: Session, business_id: int) -> Dict[str, Any]:
    """Evaluate SKU price performance, discount tiers, elasticity, historical changes, and price scenarios."""
    cache_key = f"analytics:{business_id}:pricing"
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
    comp_rows = db.query(CompetitorProduct).filter(CompetitorProduct.business_id == business_id).all()
    history_rows = (
        db.query(ProductPriceHistory)
        .filter(ProductPriceHistory.business_id == business_id)
        .order_by(ProductPriceHistory.recorded_at.desc())
        .limit(120)
        .all()
    )

    comp_avg_by_pid: dict[int, float] = {}
    comp_bucket: dict[int, list[float]] = defaultdict(list)
    for c in comp_rows:
        if c.product_id:
            comp_bucket[c.product_id].append(float(c.promo_price or c.competitor_price))
    for pid, vals in comp_bucket.items():
        comp_avg_by_pid[pid] = float(np.mean(vals))

    prod_sales: dict[int, dict[str, Any]] = defaultdict(
        lambda: {"full_units": 0, "disc_units": 0, "revenue": 0.0, "cogs": 0.0, "discount_sum": 0.0}
    )
    tier_stats: dict[str, dict[str, float]] = {
        "Full Price (0%)": {"orders": 0, "units": 0, "revenue": 0.0, "profit": 0.0},
        "Moderate Promo (1-15%)": {"orders": 0, "units": 0, "revenue": 0.0, "profit": 0.0},
        "Deep Discount (>15%)": {"orders": 0, "units": 0, "revenue": 0.0, "profit": 0.0},
    }

    for item in items:
        gross = item.unit_price * item.quantity
        disc_pct = (item.discount_amount / gross) * 100.0 if gross > 0 else 0.0
        profit = item.line_total - (item.unit_cost * item.quantity)

        ps = prod_sales[item.product_id]
        ps["revenue"] += item.line_total
        ps["cogs"] += item.unit_cost * item.quantity
        ps["discount_sum"] += item.discount_amount
        if disc_pct > 0.5:
            ps["disc_units"] += item.quantity
        else:
            ps["full_units"] += item.quantity

        if disc_pct <= 0.5:
            tkey = "Full Price (0%)"
        elif disc_pct <= 15.0:
            tkey = "Moderate Promo (1-15%)"
        else:
            tkey = "Deep Discount (>15%)"
        tier_stats[tkey]["orders"] += 1
        tier_stats[tkey]["units"] += item.quantity
        tier_stats[tkey]["revenue"] += item.line_total
        tier_stats[tkey]["profit"] += profit

    discount_effectiveness = []
    for tier, vals in tier_stats.items():
        rev = round(vals["revenue"], 2)
        prof = round(vals["profit"], 2)
        discount_effectiveness.append(
            {
                "tier": tier,
                "line_items": int(vals["orders"]),
                "units": int(vals["units"]),
                "revenue": rev,
                "profit": prof,
                "margin_pct": round((prof / rev) * 100.0, 2) if rev > 0 else 0.0,
            }
        )

    # Empirical price-sensitivity analysis across SKUs
    sku_pricing: List[Dict[str, Any]] = []
    margins: List[float] = []
    for p in products:
        ps = prod_sales[p.id]
        total_units = ps["full_units"] + ps["disc_units"]
        rev = ps["revenue"]
        profit = rev - ps["cogs"]
        margin_pct = round((profit / rev) * 100.0, 2) if rev > 0 else round(((p.unit_price - p.cost_price) / max(p.unit_price, 0.01)) * 100.0, 2)
        margins.append(margin_pct)
        market_avg = comp_avg_by_pid.get(p.id, p.unit_price)
        price_vs_market_pct = round(((p.unit_price - market_avg) / max(market_avg, 0.01)) * 100.0, 2)

        # Estimate SKU elasticity from margin buffer + promo lift share
        promo_share = ps["disc_units"] / max(total_units, 1)
        est_elasticity = round(-0.85 - (promo_share * 0.9) - (0.25 if p.unit_price > 100 else 0.0), 2)

        if price_vs_market_pct > 7.0 and margin_pct > 45.0:
            suggested_price = round(market_avg * 1.01, 2)
            strategy = "Competitive Match (-Price / +Volume)"
            proj_rev_delta_pct = round(abs(est_elasticity) * ((p.unit_price - suggested_price) / p.unit_price) * 65.0, 1)
        elif price_vs_market_pct < -5.0 and p.rating_avg >= 4.4:
            suggested_price = round(min(market_avg * 0.98, p.unit_price * 1.06), 2)
            strategy = "Margin Expansion (+Price / High Rating)"
            proj_rev_delta_pct = round(((suggested_price - p.unit_price) / p.unit_price) * 70.0, 1)
        else:
            suggested_price = p.unit_price
            strategy = "Hold Optimal Parity"
            proj_rev_delta_pct = 0.0

        sku_pricing.append(
            {
                "product_id": p.id,
                "sku": p.sku,
                "name": p.name,
                "category": p.category.name if p.category else "General",
                "current_price": round(p.unit_price, 2),
                "cost_price": round(p.cost_price, 2),
                "competitor_avg_price": round(market_avg, 2),
                "price_vs_market_pct": price_vs_market_pct,
                "units_sold": total_units,
                "revenue": round(rev, 2),
                "margin_pct": margin_pct,
                "estimated_elasticity": est_elasticity,
                "suggested_price": suggested_price,
                "recommended_strategy": strategy,
                "projected_revenue_delta_pct": proj_rev_delta_pct,
            }
        )

    prod_name_map = {p.id: p.name for p in products}
    price_history = [
        {
            "id": h.id,
            "product_id": h.product_id,
            "product_name": prod_name_map.get(h.product_id, f"SKU #{h.product_id}"),
            "old_price": round(h.old_price, 2),
            "new_price": round(h.new_price, 2),
            "change_pct": round(((h.new_price - h.old_price) / max(h.old_price, 0.01)) * 100.0, 2),
            "change_reason": h.change_reason,
            "recorded_at": h.recorded_at,
        }
        for h in history_rows[:40]
    ]

    result = {
        "summary": {
            "avg_gross_margin_pct": round(float(np.mean(margins)) if margins else 0.0, 2),
            "avg_estimated_elasticity": round(float(np.mean([s["estimated_elasticity"] for s in sku_pricing])) if sku_pricing else -1.2, 2),
            "repricing_candidates": sum(1 for s in sku_pricing if s["suggested_price"] != s["current_price"]),
            "price_changes_recorded": len(history_rows),
        },
        "discount_effectiveness": discount_effectiveness,
        "sku_pricing": sorted(sku_pricing, key=lambda x: abs(x["projected_revenue_delta_pct"]), reverse=True),
        "price_history": price_history,
    }
    cache.set(cache_key, result, ttl_seconds=120)
    return result

