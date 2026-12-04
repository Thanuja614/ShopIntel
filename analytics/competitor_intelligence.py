"""Competitor intelligence, category price indexing, and market positioning analytics."""

from collections import defaultdict
from typing import Any, Dict, List, Optional

import numpy as np
from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.catalog import Product
from backend.db.models.intelligence import CompetitorProduct


def get_competitor_intelligence(
    db: Session,
    business_id: int,
    competitor_name: Optional[str] = None,
    category: Optional[str] = None,
) -> Dict[str, Any]:
    """Analyze competitor pricing, market positioning, promo activity, and stockout opportunities."""
    cache_key = f"analytics:{business_id}:competitors:{competitor_name}:{category}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    query = db.query(CompetitorProduct).filter(CompetitorProduct.business_id == business_id)
    if competitor_name:
        query = query.filter(CompetitorProduct.competitor_name == competitor_name)
    if category:
        query = query.filter(CompetitorProduct.category_name == category)
    comp_rows = query.all()

    products = (
        db.query(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory))
        .filter(Product.business_id == business_id)
        .all()
    )
    prod_map = {p.id: p for p in products}

    if not comp_rows:
        return {
            "summary": {
                "tracked_listings": 0,
                "competitors_count": 0,
                "avg_price_index": 100.0,
                "cheaper_than_market_pct": 0.0,
                "stockout_opportunities": 0,
            },
            "competitor_profiles": [],
            "category_comparison": [],
            "product_comparisons": [],
            "opportunities": [],
        }

    comp_stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"prices": [], "our_prices": [], "ratings": [], "promos": 0, "oos": 0, "count": 0}
    )
    cat_stats: dict[str, dict[str, list[float]]] = defaultdict(lambda: {"our": [], "comp": []})

    comparisons: List[Dict[str, Any]] = []
    opportunities: List[Dict[str, Any]] = []
    price_indices: List[float] = []
    cheaper_count = 0

    for row in comp_rows:
        matched = prod_map.get(row.product_id) if row.product_id else None
        our_price = float(matched.unit_price) if matched else float(row.competitor_price)
        our_rating = float(matched.rating_avg) if matched else 4.2
        our_stock = matched.inventory.quantity_on_hand if matched and matched.inventory else 0

        eff_comp_price = float(row.promo_price) if row.promo_price else float(row.competitor_price)
        diff_pct = round(((our_price - eff_comp_price) / max(eff_comp_price, 0.01)) * 100.0, 2)
        price_index = round((our_price / max(eff_comp_price, 0.01)) * 100.0, 1)
        price_indices.append(price_index)
        if our_price <= eff_comp_price:
            cheaper_count += 1

        position = (
            "Price Leader"
            if diff_pct <= -4.0
            else ("Premium Priced" if diff_pct >= 5.0 else "Market Parity")
        )

        cs = comp_stats[row.competitor_name]
        cs["prices"].append(eff_comp_price)
        cs["our_prices"].append(our_price)
        cs["ratings"].append(row.rating_avg)
        cs["count"] += 1
        if row.promo_price:
            cs["promos"] += 1
        if row.availability_status == "out_of_stock":
            cs["oos"] += 1

        cat_stats[row.category_name]["our"].append(our_price)
        cat_stats[row.category_name]["comp"].append(eff_comp_price)

        entry = {
            "id": row.id,
            "product_id": row.product_id,
            "our_sku": matched.sku if matched else "UNMATCHED",
            "our_product_name": matched.name if matched else row.product_name,
            "our_price": round(our_price, 2),
            "our_rating": round(our_rating, 2),
            "competitor_name": row.competitor_name,
            "competitor_sku": row.competitor_sku,
            "competitor_price": round(row.competitor_price, 2),
            "promo_price": round(row.promo_price, 2) if row.promo_price else None,
            "effective_competitor_price": round(eff_comp_price, 2),
            "price_gap_pct": diff_pct,
            "price_index": price_index,
            "competitor_rating": row.rating_avg,
            "review_count": row.review_count,
            "market_tier": row.market_tier,
            "availability_status": row.availability_status,
            "position": position,
            "is_synthetic": row.is_synthetic,
        }
        comparisons.append(entry)

        if row.availability_status == "out_of_stock" and our_stock > 10:
            opportunities.append(
                {
                    "type": "Competitor Stockout",
                    "product_name": entry["our_product_name"],
                    "competitor": row.competitor_name,
                    "detail": f"{row.competitor_name} is out of stock while ShopIntel holds {our_stock} units.",
                    "recommended_action": "Increase paid search bid or hold full margin pricing.",
                }
            )
        elif diff_pct >= 12.0 and our_rating >= row.rating_avg:
            opportunities.append(
                {
                    "type": "Price Gap Alert",
                    "product_name": entry["our_product_name"],
                    "competitor": row.competitor_name,
                    "detail": f"ShopIntel is priced {diff_pct:+.1f}% above {row.competitor_name} (${our_price:.2f} vs ${eff_comp_price:.2f}).",
                    "recommended_action": "Test a 5-8% promotional match to defend conversion share.",
                }
            )

    competitor_profiles = []
    for cname, stats in sorted(comp_stats.items()):
        avg_c = float(np.mean(stats["prices"]))
        avg_o = float(np.mean(stats["our_prices"]))
        competitor_profiles.append(
            {
                "competitor_name": cname,
                "tracked_skus": stats["count"],
                "avg_competitor_price": round(avg_c, 2),
                "avg_our_price": round(avg_o, 2),
                "relative_index": round((avg_o / max(avg_c, 0.01)) * 100.0, 1),
                "avg_rating": round(float(np.mean(stats["ratings"])), 2),
                "active_promos": stats["promos"],
                "out_of_stock_count": stats["oos"],
            }
        )

    category_comparison = []
    for cat, vals in sorted(cat_stats.items()):
        our_avg = float(np.mean(vals["our"]))
        comp_avg = float(np.mean(vals["comp"]))
        category_comparison.append(
            {
                "category": cat,
                "our_avg_price": round(our_avg, 2),
                "competitor_avg_price": round(comp_avg, 2),
                "price_index": round((our_avg / max(comp_avg, 0.01)) * 100.0, 1),
            }
        )

    result = {
        "summary": {
            "tracked_listings": len(comparisons),
            "competitors_count": len(competitor_profiles),
            "avg_price_index": round(float(np.mean(price_indices)), 1),
            "cheaper_than_market_pct": round((cheaper_count / max(len(comparisons), 1)) * 100.0, 1),
            "stockout_opportunities": sum(1 for o in opportunities if o["type"] == "Competitor Stockout"),
        },
        "competitor_profiles": competitor_profiles,
        "category_comparison": category_comparison,
        "product_comparisons": sorted(comparisons, key=lambda x: abs(x["price_gap_pct"]), reverse=True),
        "opportunities": opportunities[:15],
    }
    cache.set(cache_key, result, ttl_seconds=120)
    return result


def create_competitor_listing(
    db: Session,
    business_id: int,
    payload: Dict[str, Any],
) -> CompetitorProduct:
    """Create a new tracked competitor product listing."""
    record = CompetitorProduct(
        business_id=business_id,
        product_id=payload.get("product_id"),
        competitor_name=payload["competitor_name"].strip(),
        competitor_sku=payload["competitor_sku"].strip(),
        product_name=payload["product_name"].strip(),
        category_name=payload["category_name"].strip(),
        competitor_price=float(payload["competitor_price"]),
        promo_price=float(payload["promo_price"]) if payload.get("promo_price") else None,
        rating_avg=float(payload.get("rating_avg", 4.1)),
        review_count=int(payload.get("review_count", 0)),
        market_tier=payload.get("market_tier", "mid_market"),
        availability_status=payload.get("availability_status", "in_stock"),
        source_name=payload.get("source_name", "manual_entry"),
        is_synthetic=bool(payload.get("is_synthetic", False)),
    )
    db.add(record)
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(record)
    return record

