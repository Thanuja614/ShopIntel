"""Returns, refund tracking, reason classification, and potential return fraud indicators."""

from collections import defaultdict
from typing import Any, Dict, List

from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.catalog import Product
from backend.db.models.commerce import Customer, Order, OrderItem


def get_returns_and_refund_analytics(db: Session, business_id: int) -> Dict[str, Any]:
    """Analyze product returns, refund volume, reason distribution, and suspicious return patterns."""
    cache_key = f"analytics:{business_id}:returns"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    orders = (
        db.query(Order)
        .options(joinedload(Order.customer), joinedload(Order.items).joinedload(OrderItem.product).joinedload(Product.category))
        .filter(Order.business_id == business_id)
        .all()
    )

    total_units = 0
    returned_units = 0
    gross_sales = 0.0
    refund_amount = 0.0

    reason_stats: dict[str, dict[str, Any]] = defaultdict(lambda: {"count": 0, "refund_amount": 0.0})
    sku_stats: dict[int, dict[str, Any]] = {}
    cust_stats: dict[int, dict[str, Any]] = {}

    for o in orders:
        c = o.customer
        if c and c.id not in cust_stats:
            cust_stats[c.id] = {
                "customer_id": c.id,
                "full_name": c.full_name,
                "email": c.email,
                "total_orders": 0,
                "total_items": 0,
                "returned_items": 0,
                "refund_value": 0.0,
                "total_spend": 0.0,
            }
        if c:
            cust_stats[c.id]["total_orders"] += 1
            cust_stats[c.id]["total_spend"] += o.total_amount

        for item in o.items:
            total_units += item.quantity
            gross_sales += item.line_total
            p = item.product
            if p and p.id not in sku_stats:
                sku_stats[p.id] = {
                    "product_id": p.id,
                    "sku": p.sku,
                    "name": p.name,
                    "category": p.category.name if p.category else "General",
                    "units_sold": 0,
                    "returned_units": 0,
                    "refund_amount": 0.0,
                }
            if p:
                sku_stats[p.id]["units_sold"] += item.quantity

            if c:
                cust_stats[c.id]["total_items"] += item.quantity

            if item.is_returned:
                returned_units += item.quantity
                refund_amount += item.line_total
                reason = item.return_reason or "Unspecified"
                reason_stats[reason]["count"] += item.quantity
                reason_stats[reason]["refund_amount"] += item.line_total
                if p:
                    sku_stats[p.id]["returned_units"] += item.quantity
                    sku_stats[p.id]["refund_amount"] += item.line_total
                if c:
                    cust_stats[c.id]["returned_items"] += item.quantity
                    cust_stats[c.id]["refund_value"] += item.line_total

    sku_rows: List[Dict[str, Any]] = []
    for row in sku_stats.values():
        rate = round((row["returned_units"] / max(row["units_sold"], 1)) * 100.0, 2)
        sku_rows.append(
            {
                **row,
                "refund_amount": round(row["refund_amount"], 2),
                "return_rate_pct": rate,
            }
        )
    sku_rows.sort(key=lambda x: (x["return_rate_pct"], x["returned_units"]), reverse=True)

    reason_rows = [
        {
            "reason": k,
            "returned_units": v["count"],
            "refund_amount": round(v["refund_amount"], 2),
            "share_pct": round((v["count"] / max(returned_units, 1)) * 100.0, 1),
        }
        for k, v in sorted(reason_stats.items(), key=lambda x: x[1]["count"], reverse=True)
    ]

    fraud_indicators: List[Dict[str, Any]] = []
    for cs in cust_stats.values():
        if cs["total_items"] < 3 or cs["returned_items"] == 0:
            continue
        cust_ret_rate = (cs["returned_items"] / cs["total_items"]) * 100.0
        refund_ratio = (cs["refund_value"] / max(cs["total_spend"], 1.0)) * 100.0
        if cust_ret_rate >= 18.0 or cs["returned_items"] >= 3:
            signal = (
                "High Return Velocity"
                if cust_ret_rate >= 25.0
                else ("Elevated Refund Ratio" if refund_ratio >= 20.0 else "Repeat Return Watch")
            )
            fraud_indicators.append(
                {
                    "customer_id": cs["customer_id"],
                    "full_name": cs["full_name"],
                    "email": cs["email"],
                    "total_orders": cs["total_orders"],
                    "returned_items": cs["returned_items"],
                    "return_rate_pct": round(cust_ret_rate, 1),
                    "refund_value": round(cs["refund_value"], 2),
                    "signal": signal,
                    "risk_level": "High" if cust_ret_rate >= 25.0 or cs["returned_items"] >= 4 else "Medium",
                }
            )
    fraud_indicators.sort(key=lambda x: (x["return_rate_pct"], x["refund_value"]), reverse=True)

    result = {
        "summary": {
            "total_units_sold": total_units,
            "returned_units": returned_units,
            "overall_return_rate_pct": round((returned_units / max(total_units, 1)) * 100.0, 2),
            "total_refund_amount": round(refund_amount, 2),
            "refund_pct_of_sales": round((refund_amount / max(gross_sales, 1.0)) * 100.0, 2),
            "flagged_customers": len(fraud_indicators),
        },
        "reason_breakdown": reason_rows,
        "frequently_returned_products": sku_rows[:15],
        "fraud_indicators": fraud_indicators[:15],
    }
    cache.set(cache_key, result, ttl_seconds=120)
    return result

