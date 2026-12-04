"""Core business, product, cart funnel, inventory, and marketing analytics."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.catalog import Category, Inventory, Product
from backend.db.models.commerce import CartActivity, Customer, Order, OrderItem, PaymentTransaction, ShoppingCart
from backend.db.models.intelligence import MarketingCampaign


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def _load_orders_df(
    db: Session,
    business_id: int,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> pd.DataFrame:
    """Load orders into a Pandas DataFrame with optional date bounds."""
    query = db.query(Order).filter(Order.business_id == business_id)
    if start_date:
        query = query.filter(Order.ordered_at >= _ensure_utc(start_date))
    if end_date:
        query = query.filter(Order.ordered_at <= _ensure_utc(end_date))
    orders = query.all()
    if not orders:
        return pd.DataFrame(
            columns=[
                "id",
                "customer_id",
                "campaign_id",
                "status",
                "subtotal_amount",
                "discount_amount",
                "tax_amount",
                "shipping_amount",
                "total_amount",
                "channel",
                "ordered_at",
            ]
        )
    return pd.DataFrame(
        [
            {
                "id": o.id,
                "customer_id": o.customer_id,
                "campaign_id": o.campaign_id,
                "status": o.status,
                "subtotal_amount": float(o.subtotal_amount),
                "discount_amount": float(o.discount_amount),
                "tax_amount": float(o.tax_amount),
                "shipping_amount": float(o.shipping_amount),
                "total_amount": float(o.total_amount),
                "channel": o.channel,
                "ordered_at": pd.Timestamp(_ensure_utc(o.ordered_at)),
            }
            for o in orders
        ]
    )


def get_business_dashboard(
    db: Session,
    business_id: int,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    category: Optional[str] = None,
    segment: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute executive dashboard KPIs, monthly/yearly sales, growth, filters, and recent activity."""
    cache_key = f"analytics:{business_id}:dashboard:{start_date}:{end_date}:{category}:{segment}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    df = _load_orders_df(db, business_id, start_date, end_date)
    if segment:
        seg_cust_ids = {
            c.id
            for c in db.query(Customer.id)
            .filter(Customer.business_id == business_id, Customer.segment_label == segment)
            .all()
        }
        df = df[df["customer_id"].isin(seg_cust_ids)] if not df.empty else df

    if category and not df.empty:
        cat_prod_ids = {
            p.id
            for p in db.query(Product.id)
            .join(Category, Product.category_id == Category.id)
            .filter(Product.business_id == business_id, Category.name == category)
            .all()
        }
        matching_order_ids = {
            oi.order_id
            for oi in db.query(OrderItem.order_id)
            .filter(OrderItem.order_id.in_(df["id"].tolist()), OrderItem.product_id.in_(cat_prod_ids))
            .all()
        } if cat_prod_ids else set()
        df = df[df["id"].isin(matching_order_ids)]

    total_customers = db.query(Customer).filter(Customer.business_id == business_id).count()
    total_products = db.query(Product).filter(Product.business_id == business_id, Product.is_active.is_(True)).count()

    if df.empty:
        empty_res = {
            "kpis": {
                "total_revenue": 0.0,
                "total_orders": 0,
                "total_customers": total_customers,
                "total_products": total_products,
                "average_order_value": 0.0,
                "revenue_growth_pct": 0.0,
                "gross_margin_pct": 0.0,
            },
            "monthly_sales": [],
            "yearly_sales": [],
            "channel_breakdown": [],
            "customer_acquisition": [],
            "recent_activities": [],
        }
        cache.set(cache_key, empty_res, ttl_seconds=120)
        return empty_res

    total_revenue = round(float(df["total_amount"].sum()), 2)
    total_orders = int(len(df))
    aov = round(total_revenue / max(total_orders, 1), 2)

    # Period-over-period growth (second half vs first half of selected window)
    df_sorted = df.sort_values("ordered_at")
    midpoint = df_sorted["ordered_at"].min() + (df_sorted["ordered_at"].max() - df_sorted["ordered_at"].min()) / 2
    prev_rev = float(df_sorted[df_sorted["ordered_at"] < midpoint]["total_amount"].sum())
    curr_rev = float(df_sorted[df_sorted["ordered_at"] >= midpoint]["total_amount"].sum())
    growth_pct = round(((curr_rev - prev_rev) / prev_rev) * 100.0, 2) if prev_rev > 0 else 0.0

    # Gross margin from order items
    order_ids = df["id"].tolist()
    items = db.query(OrderItem).filter(OrderItem.order_id.in_(order_ids)).all() if order_ids else []
    item_rev = sum(i.line_total for i in items)
    item_cost = sum(i.unit_cost * i.quantity for i in items)
    gross_margin_pct = round(((item_rev - item_cost) / item_rev) * 100.0, 2) if item_rev > 0 else 0.0

    df_sorted["month"] = df_sorted["ordered_at"].dt.strftime("%Y-%m")
    df_sorted["year"] = df_sorted["ordered_at"].dt.strftime("%Y")

    monthly_grp = (
        df_sorted.groupby("month", as_index=False)
        .agg(revenue=("total_amount", "sum"), orders=("id", "count"), avg_order_value=("total_amount", "mean"))
        .sort_values("month")
    )
    monthly_sales = [
        {
            "month": row["month"],
            "revenue": round(float(row["revenue"]), 2),
            "orders": int(row["orders"]),
            "avg_order_value": round(float(row["avg_order_value"]), 2),
        }
        for _, row in monthly_grp.iterrows()
    ]

    yearly_grp = (
        df_sorted.groupby("year", as_index=False)
        .agg(revenue=("total_amount", "sum"), orders=("id", "count"))
        .sort_values("year")
    )
    yearly_sales = [
        {"year": row["year"], "revenue": round(float(row["revenue"]), 2), "orders": int(row["orders"])}
        for _, row in yearly_grp.iterrows()
    ]

    chan_grp = (
        df_sorted.groupby("channel", as_index=False)
        .agg(revenue=("total_amount", "sum"), orders=("id", "count"))
        .sort_values("revenue", ascending=False)
    )
    channel_breakdown = [
        {"channel": row["channel"], "revenue": round(float(row["revenue"]), 2), "orders": int(row["orders"])}
        for _, row in chan_grp.iterrows()
    ]

    custs = db.query(Customer).filter(Customer.business_id == business_id).all()
    acq_counts: dict[str, int] = defaultdict(int)
    for c in custs:
        acq_counts[c.acquisition_channel] += 1
    customer_acquisition = [
        {"channel": k, "customers": v}
        for k, v in sorted(acq_counts.items(), key=lambda x: x[1], reverse=True)
    ]

    recent_orders = (
        db.query(Order)
        .options(joinedload(Order.customer))
        .filter(Order.business_id == business_id)
        .order_by(Order.ordered_at.desc())
        .limit(8)
        .all()
    )
    recent_activities = [
        {
            "type": "order",
            "reference": o.order_number,
            "actor": o.customer.full_name if o.customer else f"Customer #{o.customer_id}",
            "channel": o.channel,
            "amount": round(o.total_amount, 2),
            "status": o.status,
            "timestamp": o.ordered_at,
        }
        for o in recent_orders
    ]

    result = {
        "kpis": {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "total_customers": total_customers,
            "total_products": total_products,
            "average_order_value": aov,
            "revenue_growth_pct": growth_pct,
            "gross_margin_pct": gross_margin_pct,
        },
        "monthly_sales": monthly_sales,
        "yearly_sales": yearly_sales,
        "channel_breakdown": channel_breakdown,
        "customer_acquisition": customer_acquisition,
        "recent_activities": recent_activities,
    }
    cache.set(cache_key, result, ttl_seconds=120)
    return result


def compare_business_periods(
    db: Session,
    business_id: int,
    days: int = 30,
) -> Dict[str, Any]:
    """Compare current N-day period against the preceding N-day period."""
    now = datetime.now(timezone.utc)
    curr_start = now - timedelta(days=days)
    prev_start = now - timedelta(days=days * 2)

    curr = get_business_dashboard(db, business_id, start_date=curr_start, end_date=now)["kpis"]
    prev = get_business_dashboard(db, business_id, start_date=prev_start, end_date=curr_start)["kpis"]

    def _pct_delta(a: float, b: float) -> float:
        return round(((a - b) / b) * 100.0, 2) if b > 0 else (100.0 if a > 0 else 0.0)

    return {
        "window_days": days,
        "current_period": curr,
        "previous_period": prev,
        "deltas_pct": {
            "revenue": _pct_delta(curr["total_revenue"], prev["total_revenue"]),
            "orders": _pct_delta(curr["total_orders"], prev["total_orders"]),
            "average_order_value": _pct_delta(curr["average_order_value"], prev["average_order_value"]),
        },
    }


def get_product_performance(db: Session, business_id: int) -> Dict[str, Any]:
    """Analyze best-selling, least-performing, category performance, conversion, returns, and margin."""
    cache_key = f"analytics:{business_id}:products"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    products = (
        db.query(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory))
        .filter(Product.business_id == business_id)
        .all()
    )
    items = (
        db.query(OrderItem)
        .join(Order, OrderItem.order_id == Order.id)
        .filter(Order.business_id == business_id)
        .all()
    )

    stats: dict[int, dict[str, Any]] = {}
    for p in products:
        stats[p.id] = {
            "product_id": p.id,
            "sku": p.sku,
            "name": p.name,
            "category": p.category.name if p.category else "Uncategorized",
            "brand": p.brand or "N/A",
            "unit_price": p.unit_price,
            "cost_price": p.cost_price,
            "units_sold": 0,
            "revenue": 0.0,
            "profit": 0.0,
            "returned_units": 0,
            "view_count": max(p.view_count, 1),
            "rating_avg": p.rating_avg,
            "stock_on_hand": p.inventory.quantity_on_hand if p.inventory else 0,
        }

    for item in items:
        row = stats.get(item.product_id)
        if not row:
            continue
        row["units_sold"] += item.quantity
        row["revenue"] += item.line_total
        row["profit"] += item.line_total - (item.unit_cost * item.quantity)
        if item.is_returned:
            row["returned_units"] += item.quantity

    perf_list: List[Dict[str, Any]] = []
    cat_agg: dict[str, dict[str, float]] = defaultdict(lambda: {"revenue": 0.0, "profit": 0.0, "units": 0.0})

    for row in stats.values():
        rev = round(row["revenue"], 2)
        prof = round(row["profit"], 2)
        units = row["units_sold"]
        margin_pct = round((prof / rev) * 100.0, 2) if rev > 0 else 0.0
        conv_pct = round(min((units / row["view_count"]) * 100.0, 100.0), 2)
        ret_pct = round((row["returned_units"] / units) * 100.0, 2) if units > 0 else 0.0
        perf_list.append(
            {
                **row,
                "revenue": rev,
                "profit": prof,
                "margin_pct": margin_pct,
                "conversion_rate_pct": conv_pct,
                "return_rate_pct": ret_pct,
            }
        )
        cat_agg[row["category"]]["revenue"] += rev
        cat_agg[row["category"]]["profit"] += prof
        cat_agg[row["category"]]["units"] += units

    best_selling = sorted(perf_list, key=lambda x: x["revenue"], reverse=True)
    least_performing = sorted(perf_list, key=lambda x: (x["units_sold"], x["revenue"]))
    categories = [
        {
            "category": cat,
            "revenue": round(vals["revenue"], 2),
            "profit": round(vals["profit"], 2),
            "units_sold": int(vals["units"]),
        }
        for cat, vals in sorted(cat_agg.items(), key=lambda x: x[1]["revenue"], reverse=True)
    ]

    result = {
        "products": best_selling,
        "best_selling": best_selling[:10],
        "least_performing": least_performing[:10],
        "category_performance": categories,
    }
    cache.set(cache_key, result, ttl_seconds=120)
    return result


def get_cart_and_funnel_analytics(db: Session, business_id: int) -> Dict[str, Any]:
    """Analyze shopping cart abandonment, checkout conversion, purchase funnel, and payment failures."""
    carts = db.query(ShoppingCart).filter(ShoppingCart.business_id == business_id).all()
    cart_ids = [c.id for c in carts]
    activities = db.query(CartActivity).filter(CartActivity.cart_id.in_(cart_ids)).all() if cart_ids else []

    total_carts = len(carts)
    abandoned_carts = [c for c in carts if c.status == "abandoned"]
    converted_carts = [c for c in carts if c.status == "converted"]
    abandonment_rate = round((len(abandoned_carts) / max(total_carts, 1)) * 100.0, 2)
    conversion_rate = round((len(converted_carts) / max(total_carts, 1)) * 100.0, 2)
    abandoned_value = round(sum(c.estimated_value for c in abandoned_carts), 2)

    stage_counts: dict[str, int] = defaultdict(int)
    abandoned_prod_counts: dict[int, int] = defaultdict(int)
    for act in activities:
        stage_counts[act.event_type] += 1
        if act.product_id and act.cart_id in {c.id for c in abandoned_carts}:
            abandoned_prod_counts[act.product_id] += 1

    prod_map = {
        p.id: p.name
        for p in db.query(Product).filter(Product.business_id == business_id).all()
    }
    frequently_abandoned = [
        {"product_id": pid, "product_name": prod_map.get(pid, f"Product #{pid}"), "abandon_events": cnt}
        for pid, cnt in sorted(abandoned_prod_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    ]

    failed_payments = (
        db.query(PaymentTransaction)
        .join(Order, PaymentTransaction.order_id == Order.id)
        .filter(Order.business_id == business_id, PaymentTransaction.status != "succeeded")
        .count()
    )

    funnel = [
        {"stage": "Product View", "count": stage_counts.get("view", total_carts)},
        {"stage": "Add to Cart", "count": stage_counts.get("add_to_cart", total_carts)},
        {"stage": "Checkout Started", "count": stage_counts.get("checkout_start", len(converted_carts))},
        {"stage": "Order Completed", "count": stage_counts.get("purchase", len(converted_carts))},
    ]

    return {
        "summary": {
            "total_carts": total_carts,
            "converted_carts": len(converted_carts),
            "abandoned_carts": len(abandoned_carts),
            "abandonment_rate_pct": abandonment_rate,
            "checkout_conversion_pct": conversion_rate,
            "recoverable_revenue": abandoned_value,
            "failed_payments": failed_payments + stage_counts.get("payment_fail", 0),
        },
        "funnel": funnel,
        "frequently_abandoned_products": frequently_abandoned,
    }


def get_inventory_analytics(db: Session, business_id: int) -> Dict[str, Any]:
    """Compute stock monitoring, low-stock alerts, overstock, turnover, and restock recommendations."""
    now = datetime.now(timezone.utc)
    cutoff_30d = now - timedelta(days=30)

    products = (
        db.query(Product)
        .options(joinedload(Product.inventory), joinedload(Product.supplier), joinedload(Product.category))
        .filter(Product.business_id == business_id)
        .all()
    )
    recent_items = (
        db.query(OrderItem)
        .join(Order, OrderItem.order_id == Order.id)
        .filter(Order.business_id == business_id, Order.ordered_at >= cutoff_30d)
        .all()
    )

    units_30d: dict[int, int] = defaultdict(int)
    for item in recent_items:
        units_30d[item.product_id] += item.quantity

    rows: List[Dict[str, Any]] = []
    low_stock_alerts: List[Dict[str, Any]] = []
    overstock_items: List[Dict[str, Any]] = []
    total_inventory_value = 0.0

    for p in products:
        inv = p.inventory
        qty = inv.quantity_on_hand if inv else 0
        reorder_pt = inv.reorder_point if inv else 20
        max_lvl = inv.max_stock_level if inv else 300
        lead_days = p.supplier.lead_time_days if p.supplier else 7
        sold_30 = units_30d.get(p.id, 0)
        daily_velocity = max(sold_30 / 30.0, 0.05)
        days_of_supply = round(qty / daily_velocity, 1)
        annualized_turnover = round((sold_30 * 12) / max(qty, 1), 2)
        target_stock = int(np.ceil(daily_velocity * (lead_days + 21)))
        suggested_restock = max(0, target_stock - qty)
        stock_value = round(qty * p.cost_price, 2)
        total_inventory_value += stock_value

        status = "healthy"
        if qty <= reorder_pt or days_of_supply <= lead_days:
            status = "low_stock"
        elif qty >= max_lvl * 0.85 or days_of_supply > 180:
            status = "overstock"

        entry = {
            "product_id": p.id,
            "sku": p.sku,
            "name": p.name,
            "category": p.category.name if p.category else "Uncategorized",
            "quantity_on_hand": qty,
            "reorder_point": reorder_pt,
            "sold_last_30d": sold_30,
            "daily_velocity": round(daily_velocity, 2),
            "days_of_supply": days_of_supply,
            "turnover_ratio": annualized_turnover,
            "suggested_restock_qty": suggested_restock,
            "stock_value": stock_value,
            "status": status,
        }
        rows.append(entry)
        if status == "low_stock":
            low_stock_alerts.append(entry)
        elif status == "overstock":
            overstock_items.append(entry)

    return {
        "summary": {
            "total_skus": len(rows),
            "total_inventory_cost_value": round(total_inventory_value, 2),
            "low_stock_count": len(low_stock_alerts),
            "overstock_count": len(overstock_items),
            "avg_turnover_ratio": round(float(np.mean([r["turnover_ratio"] for r in rows])) if rows else 0.0, 2),
        },
        "items": sorted(rows, key=lambda x: x["days_of_supply"]),
        "low_stock_alerts": low_stock_alerts,
        "overstock_items": overstock_items,
    }


def get_marketing_analytics(db: Session, business_id: int) -> Dict[str, Any]:
    """Compute campaign ROI, ROAS, CAC, CTR, conversion rates, and discount impact."""
    campaigns = db.query(MarketingCampaign).filter(MarketingCampaign.business_id == business_id).all()
    orders = db.query(Order).filter(Order.business_id == business_id).all()

    campaign_metrics: List[Dict[str, Any]] = []
    total_spend = 0.0
    total_rev = 0.0
    total_conv = 0

    for c in campaigns:
        spend = float(c.spend)
        rev = float(c.attributed_revenue)
        total_spend += spend
        total_rev += rev
        total_conv += c.conversions
        roi_pct = round(((rev - spend) / spend) * 100.0, 2) if spend > 0 else 0.0
        roas = round(rev / spend, 2) if spend > 0 else 0.0
        cac = round(spend / max(c.conversions, 1), 2)
        ctr = round((c.clicks / max(c.impressions, 1)) * 100.0, 2)
        conv_rate = round((c.conversions / max(c.clicks, 1)) * 100.0, 2)
        campaign_metrics.append(
            {
                "id": c.id,
                "name": c.name,
                "channel": c.channel,
                "status": c.status,
                "budget": c.budget,
                "spend": spend,
                "discount_percent": c.discount_percent,
                "impressions": c.impressions,
                "clicks": c.clicks,
                "conversions": c.conversions,
                "attributed_revenue": rev,
                "roi_pct": roi_pct,
                "roas": roas,
                "cac": cac,
                "ctr_pct": ctr,
                "conversion_rate_pct": conv_rate,
            }
        )

    discounted = [o for o in orders if o.discount_amount > 0]
    full_price = [o for o in orders if o.discount_amount == 0]

    # Campaign customer segmentation alignment
    cust_seg_map = {
        c.id: (c.segment_label or "Unsegmented")
        for c in db.query(Customer).filter(Customer.business_id == business_id).all()
    }
    seg_campaign_perf: dict[str, dict[str, Any]] = defaultdict(lambda: {"orders": 0, "revenue": 0.0})
    for o in orders:
        if o.campaign_id:
            seg = cust_seg_map.get(o.customer_id, "Unsegmented")
            seg_campaign_perf[seg]["orders"] += 1
            seg_campaign_perf[seg]["revenue"] += float(o.total_amount)

    campaign_segments = [
        {"segment": seg, "orders": vals["orders"], "revenue": round(vals["revenue"], 2)}
        for seg, vals in sorted(seg_campaign_perf.items(), key=lambda x: x[1]["revenue"], reverse=True)
    ]

    return {
        "summary": {
            "total_campaigns": len(campaigns),
            "total_spend": round(total_spend, 2),
            "total_attributed_revenue": round(total_rev, 2),
            "overall_roi_pct": round(((total_rev - total_spend) / total_spend) * 100.0, 2) if total_spend > 0 else 0.0,
            "blended_cac": round(total_spend / max(total_conv, 1), 2),
        },
        "campaigns": campaign_metrics,
        "campaign_segments": campaign_segments,
        "discount_impact": {
            "discounted_orders": len(discounted),
            "discounted_aov": round(float(np.mean([o.total_amount for o in discounted])) if discounted else 0.0, 2),
            "full_price_orders": len(full_price),
            "full_price_aov": round(float(np.mean([o.total_amount for o in full_price])) if full_price else 0.0, 2),
        },
    }

