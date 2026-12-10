"""Abandoned cart recovery opportunity analytics with inventory availability validation."""

from collections import defaultdict
from typing import Any

from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.catalog import Product
from backend.db.models.commerce import Customer, ShoppingCart


def get_cart_recovery_opportunities(db: Session, business_id: int) -> dict[str, Any]:
    """Identify recoverable abandoned carts and verify SKU stock availability prior to win-back campaigns."""
    cache_key = f"analytics:{business_id}:cart_recovery"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    abandoned = (
        db.query(ShoppingCart)
        .options(joinedload(ShoppingCart.activities))
        .filter(ShoppingCart.business_id == business_id, ShoppingCart.status == "abandoned")
        .order_by(ShoppingCart.estimated_value.desc())
        .all()
    )
    customers = {
        c.id: c
        for c in db.query(Customer).filter(Customer.business_id == business_id).all()
    }
    products = {
        p.id: p
        for p in db.query(Product)
        .options(joinedload(Product.inventory))
        .filter(Product.business_id == business_id)
        .all()
    }

    # Benchmark expected recovery rate assumption: payment-stage drop-off recovers higher than browsing drop-off
    recovery_weights = {"payment": 0.28, "checkout": 0.22, "cart": 0.14}
    total_abandoned_val = 0.0
    stock_backed_recoverable = 0.0
    sku_abandon_stats: dict[int, dict[str, Any]] = defaultdict(
        lambda: {"abandoned_qty": 0, "abandoned_value": 0.0}
    )

    recovery_queue: list[dict[str, Any]] = []
    for cart in abandoned:
        val = float(cart.estimated_value or 0.0)
        total_abandoned_val += val
        stage = (cart.abandoned_stage or "cart").lower()
        rate = recovery_weights.get(stage, 0.14)

        has_stock_backed_item = False
        for act in cart.activities:
            if act.product_id and act.product_id in products:
                prod = products[act.product_id]
                stock = prod.inventory.quantity_on_hand if prod.inventory else 0
                sku_abandon_stats[prod.id]["abandoned_qty"] += act.quantity
                sku_abandon_stats[prod.id]["abandoned_value"] += float(act.unit_price or prod.unit_price) * act.quantity
                if stock > 0:
                    has_stock_backed_item = True

        if has_stock_backed_item or not cart.activities:
            stock_backed_recoverable += val * rate

        cust = customers.get(cart.customer_id) if cart.customer_id else None
        suggested_incentive = 12.0 if stage == "payment" else (10.0 if val >= 150.0 else 5.0)
        recovery_queue.append(
            {
                "cart_id": cart.id,
                "customer_id": cart.customer_id,
                "customer_name": cust.full_name if cust else "Guest Visitor",
                "email": cust.email if cust else None,
                "abandoned_stage": stage,
                "item_count": cart.item_count,
                "estimated_value": round(val, 2),
                "suggested_incentive_pct": suggested_incentive,
                "projected_recovery_value": round(val * rate, 2),
                "stock_ready": has_stock_backed_item or not cart.activities,
                "updated_at": cart.updated_at.isoformat() if cart.updated_at else None,
            }
        )

    top_abandoned_skus: list[dict[str, Any]] = []
    for pid, st in sorted(sku_abandon_stats.items(), key=lambda x: x[1]["abandoned_value"], reverse=True)[:12]:
        prod = products.get(pid)
        if not prod:
            continue
        stock_on_hand = prod.inventory.quantity_on_hand if prod.inventory else 0
        top_abandoned_skus.append(
            {
                "product_id": pid,
                "sku": prod.sku,
                "name": prod.name,
                "abandoned_qty": st["abandoned_qty"],
                "abandoned_value": round(st["abandoned_value"], 2),
                "stock_on_hand": stock_on_hand,
                "eligible_for_recovery_email": stock_on_hand >= 3 and prod.is_active,
            }
        )

    result = {
        "summary": {
            "abandoned_carts": len(abandoned),
            "total_abandoned_value": round(total_abandoned_val, 2),
            "stock_backed_recoverable_value": round(stock_backed_recoverable, 2),
            "recovery_assumption_note": "Assumes 28% payment-stage, 22% checkout-stage, and 14% cart-stage win-back lift on in-stock SKUs.",
        },
        "recovery_queue": recovery_queue[:40],
        "top_abandoned_skus": top_abandoned_skus,
    }
    cache.set(cache_key, result, ttl_seconds=120)
    return result
