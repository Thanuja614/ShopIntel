"""Sales channel attribution, margin contribution, and discount dependency analytics."""

from collections import defaultdict
from typing import Any

from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.commerce import Order


def get_channel_attribution_analytics(db: Session, business_id: int) -> dict[str, Any]:
    """Evaluate revenue, gross profit, margin %, AOV, and discount rate per sales channel."""
    cache_key = f"analytics:{business_id}:channels"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    orders = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.business_id == business_id)
        .all()
    )

    stats: dict[str, dict[str, float | int]] = defaultdict(
        lambda: {"orders": 0, "revenue": 0.0, "cogs": 0.0, "discount": 0.0, "discounted_orders": 0}
    )
    total_revenue = 0.0

    for o in orders:
        ch = (o.channel or "web").lower()
        rev = float(o.total_amount)
        disc = float(o.discount_amount)
        cogs = sum(float(i.unit_cost) * i.quantity for i in o.items)
        total_revenue += rev

        bucket = stats[ch]
        bucket["orders"] = int(bucket["orders"]) + 1
        bucket["revenue"] = float(bucket["revenue"]) + rev
        bucket["cogs"] = float(bucket["cogs"]) + cogs
        bucket["discount"] = float(bucket["discount"]) + disc
        if disc > 0:
            bucket["discounted_orders"] = int(bucket["discounted_orders"]) + 1

    channels: list[dict[str, Any]] = []
    for ch, bucket in sorted(stats.items(), key=lambda x: float(x[1]["revenue"]), reverse=True):
        ord_cnt = int(bucket["orders"])
        rev = float(bucket["revenue"])
        cogs = float(bucket["cogs"])
        disc = float(bucket["discount"])
        gross_profit = rev - cogs
        channels.append(
            {
                "channel": ch,
                "orders": ord_cnt,
                "revenue": round(rev, 2),
                "revenue_share_pct": round((rev / total_revenue) * 100.0, 2) if total_revenue > 0 else 0.0,
                "gross_profit": round(gross_profit, 2),
                "gross_margin_pct": round((gross_profit / rev) * 100.0, 2) if rev > 0 else 0.0,
                "average_order_value": round(rev / max(ord_cnt, 1), 2),
                "discount_rate_pct": round((disc / max(rev + disc, 1.0)) * 100.0, 2),
                "promo_order_share_pct": round((int(bucket["discounted_orders"]) / max(ord_cnt, 1)) * 100.0, 2),
            }
        )

    result = {
        "summary": {
            "total_channels": len(channels),
            "top_channel": channels[0]["channel"] if channels else None,
            "highest_margin_channel": max(channels, key=lambda c: c["gross_margin_pct"])["channel"] if channels else None,
            "total_revenue": round(total_revenue, 2),
        },
        "channels": channels,
    }
    cache.set(cache_key, result, ttl_seconds=120)
    return result
