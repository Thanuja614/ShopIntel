"""Product lifecycle management (PLM) analytics: Introduction, Growth, Maturity, Decline."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.catalog import Product
from backend.db.models.commerce import Order, OrderItem


def get_product_lifecycle(db: Session, business_id: int) -> Dict[str, Any]:
    """Classify SKU lifecycle stages based on recent demand momentum, revenue share, and tenure."""
    cache_key = f"analytics:{business_id}:lifecycle"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    now = datetime.now(timezone.utc)
    cutoff_45 = now - timedelta(days=45)
    cutoff_90 = now - timedelta(days=90)

    products = (
        db.query(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory))
        .filter(Product.business_id == business_id)
        .all()
    )
    items = (
        db.query(OrderItem, Order.ordered_at)
        .join(Order, OrderItem.order_id == Order.id)
        .filter(Order.business_id == business_id)
        .all()
    )

    recent_units: dict[int, int] = defaultdict(int)
    prior_units: dict[int, int] = defaultdict(int)
    total_units: dict[int, int] = defaultdict(int)
    total_rev: dict[int, float] = defaultdict(float)
    first_sale: dict[int, datetime] = {}

    for item, ordered_at in items:
        dt = ordered_at.replace(tzinfo=timezone.utc) if ordered_at.tzinfo is None else ordered_at
        pid = item.product_id
        total_units[pid] += item.quantity
        total_rev[pid] += item.line_total
        if pid not in first_sale or dt < first_sale[pid]:
            first_sale[pid] = dt
        if dt >= cutoff_45:
            recent_units[pid] += item.quantity
        elif dt >= cutoff_90:
            prior_units[pid] += item.quantity

    stage_counts: dict[str, dict[str, Any]] = {
        "Introduction": {"stage": "Introduction", "skus": 0, "revenue": 0.0},
        "Growth": {"stage": "Growth", "skus": 0, "revenue": 0.0},
        "Maturity": {"stage": "Maturity", "skus": 0, "revenue": 0.0},
        "Decline": {"stage": "Decline", "skus": 0, "revenue": 0.0},
    }

    lifecycle_items: List[Dict[str, Any]] = []
    for p in products:
        rec = recent_units[p.id]
        pri = prior_units[p.id]
        tot_u = total_units[p.id]
        rev = round(total_rev[p.id], 2)
        first_dt = first_sale.get(p.id)
        age_days = (now - first_dt).days if first_dt else 0
        growth_pct = round(((rec - pri) / max(pri, 1)) * 100.0, 1)

        if age_days <= 45 or tot_u <= 8:
            stage = "Introduction"
            action = "Boost visibility with launch bundles and featured recommendations."
        elif growth_pct >= 18.0:
            stage = "Growth"
            action = "Scale inventory safety buffer and capture cross-sell margin."
        elif growth_pct <= -20.0 or (rec <= 1 and pri >= 3):
            stage = "Decline"
            action = "Evaluate replacement SKU, markdown clearance, or bundle clearance."
        else:
            stage = "Maturity"
            action = "Protect unit margin and optimize reorder cadence."

        stage_counts[stage]["skus"] += 1
        stage_counts[stage]["revenue"] = round(stage_counts[stage]["revenue"] + rev, 2)

        lifecycle_items.append(
            {
                "product_id": p.id,
                "sku": p.sku,
                "name": p.name,
                "category": p.category.name if p.category else "General",
                "lifecycle_stage": stage,
                "active_days": age_days,
                "recent_45d_units": rec,
                "prior_45d_units": pri,
                "growth_pct": growth_pct,
                "total_units": tot_u,
                "total_revenue": rev,
                "stock_on_hand": p.inventory.quantity_on_hand if p.inventory else 0,
                "recommended_action": action,
            }
        )

    lifecycle_items.sort(key=lambda x: x["total_revenue"], reverse=True)
    result = {
        "summary": {
            "total_skus": len(lifecycle_items),
            "introduction_count": stage_counts["Introduction"]["skus"],
            "growth_count": stage_counts["Growth"]["skus"],
            "maturity_count": stage_counts["Maturity"]["skus"],
            "decline_count": stage_counts["Decline"]["skus"],
        },
        "stage_breakdown": list(stage_counts.values()),
        "products": lifecycle_items,
        "declining_products": [i for i in lifecycle_items if i["lifecycle_stage"] == "Decline"],
        "growth_leaders": sorted(
            [i for i in lifecycle_items if i["lifecycle_stage"] == "Growth"],
            key=lambda x: x["growth_pct"],
            reverse=True,
        ),
    }
    cache.set(cache_key, result, ttl_seconds=120)
    return result

