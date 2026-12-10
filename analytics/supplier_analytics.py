"""Supplier performance, lead time, cost contribution, and delay risk analytics."""

from collections import defaultdict
from typing import Any

import numpy as np
from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.catalog import Product, Supplier
from backend.db.models.commerce import Order, OrderItem


def get_supplier_performance(db: Session, business_id: int) -> dict[str, Any]:
    """Evaluate supplier reliability, lead times, COGS spend, and stockout exposure."""
    cache_key = f"analytics:{business_id}:suppliers"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    suppliers = db.query(Supplier).filter(Supplier.business_id == business_id).all()
    products = (
        db.query(Product)
        .options(joinedload(Product.inventory))
        .filter(Product.business_id == business_id)
        .all()
    )
    items = (
        db.query(OrderItem)
        .join(Order, OrderItem.order_id == Order.id)
        .filter(Order.business_id == business_id)
        .all()
    )

    units_sold: dict[int, int] = defaultdict(int)
    rev_by_pid: dict[int, float] = defaultdict(float)
    cogs_by_pid: dict[int, float] = defaultdict(float)
    ret_by_pid: dict[int, int] = defaultdict(int)
    for it in items:
        units_sold[it.product_id] += it.quantity
        rev_by_pid[it.product_id] += it.line_total
        cogs_by_pid[it.product_id] += it.unit_cost * it.quantity
        if it.is_returned:
            ret_by_pid[it.product_id] += it.quantity

    prods_by_sup: dict[int, list[Product]] = defaultdict(list)
    for p in products:
        if p.supplier_id:
            prods_by_sup[p.supplier_id].append(p)

    rows: list[dict[str, Any]] = []
    for s in suppliers:
        s_prods = prods_by_sup.get(s.id, [])
        tot_units = sum(units_sold[p.id] for p in s_prods)
        tot_rev = sum(rev_by_pid[p.id] for p in s_prods)
        tot_cogs = sum(cogs_by_pid[p.id] for p in s_prods)
        tot_ret = sum(ret_by_pid[p.id] for p in s_prods)
        low_stock_skus = 0
        reorder_units = 0
        estimated_po_cost = 0.0
        for p in s_prods:
            if p.inventory and p.inventory.quantity_on_hand <= p.inventory.reorder_point:
                low_stock_skus += 1
                qty = max(p.inventory.reorder_quantity, (p.inventory.reorder_point * 2) - p.inventory.quantity_on_hand, 10)
                reorder_units += qty
                estimated_po_cost += qty * float(p.cost_price)
        ret_rate = round((tot_ret / max(tot_units, 1)) * 100.0, 2)
        composite_score = round(
            (s.reliability_score * 65.0)
            + (max(0.0, 1.0 - s.lead_time_days / 20.0) * 25.0)
            + (max(0.0, 1.0 - ret_rate / 20.0) * 10.0),
            1,
        )
        risk_status = (
            "Delay Risk"
            if (s.lead_time_days >= 9 or s.reliability_score < 0.93 or low_stock_skus >= 2)
            else ("Watch" if low_stock_skus == 1 or s.lead_time_days >= 7 else "On-Track")
        )
        rows.append(
            {
                "supplier_id": s.id,
                "name": s.name,
                "contact_email": s.contact_email,
                "lead_time_days": s.lead_time_days,
                "reliability_score_pct": round(s.reliability_score * 100.0, 1),
                "sku_count": len(s_prods),
                "units_sold": tot_units,
                "purchase_cogs_value": round(tot_cogs, 2),
                "revenue_generated": round(tot_rev, 2),
                "return_rate_pct": ret_rate,
                "low_stock_skus": low_stock_skus,
                "recommended_reorder_units": reorder_units,
                "estimated_po_cost": round(estimated_po_cost, 2),
                "performance_score": composite_score,
                "status": risk_status,
            }
        )

    rows.sort(key=lambda x: x["performance_score"], reverse=True)
    procurement_queue = sorted(
        [
            {
                "supplier_id": r["supplier_id"],
                "supplier_name": r["name"],
                "low_stock_skus": r["low_stock_skus"],
                "recommended_reorder_units": r["recommended_reorder_units"],
                "estimated_po_cost": r["estimated_po_cost"],
                "lead_time_days": r["lead_time_days"],
            }
            for r in rows
            if r["low_stock_skus"] > 0
        ],
        key=lambda x: x["estimated_po_cost"],
        reverse=True,
    )
    result = {
        "summary": {
            "total_suppliers": len(rows),
            "avg_lead_time_days": round(float(np.mean([r["lead_time_days"] for r in rows])) if rows else 0.0, 1),
            "avg_reliability_pct": round(float(np.mean([r["reliability_score_pct"] for r in rows])) if rows else 0.0, 1),
            "at_risk_suppliers": sum(1 for r in rows if r["status"] == "Delay Risk"),
            "total_recommended_po_cost": round(sum(p["estimated_po_cost"] for p in procurement_queue), 2),
        },
        "suppliers": rows,
        "procurement_queue": procurement_queue,
    }
    cache.set(cache_key, result, ttl_seconds=120)
    return result

