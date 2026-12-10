"""Regional sales, AOV, customer concentration, and repeat-rate analytics by country and city."""

from collections import defaultdict
from typing import Any

from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.db.models.commerce import Customer, Order


def get_geography_analytics(db: Session, business_id: int) -> dict[str, Any]:
    """Aggregate orders, revenue, unique buyers, and repeat-purchase rate by country and city."""
    cache_key = f"analytics:{business_id}:geography"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    orders = (
        db.query(Order)
        .options(joinedload(Order.customer))
        .filter(Order.business_id == business_id)
        .all()
    )
    customers = db.query(Customer).filter(Customer.business_id == business_id).all()

    country_cust_orders: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    country_stats: dict[str, dict[str, Any]] = defaultdict(lambda: {"orders": 0, "revenue": 0.0})
    city_stats: dict[tuple[str, str], dict[str, Any]] = defaultdict(
        lambda: {"orders": 0, "revenue": 0.0, "customers": set()}
    )

    total_rev = 0.0
    for o in orders:
        cust = o.customer
        country = (cust.country if cust and cust.country else "Unknown").upper()
        city = cust.city if cust and cust.city else "Unspecified"
        rev = float(o.total_amount)
        total_rev += rev

        country_stats[country]["orders"] += 1
        country_stats[country]["revenue"] += rev
        if cust:
            country_cust_orders[country][cust.id] += 1
            city_stats[(country, city)]["customers"].add(cust.id)
        city_stats[(country, city)]["orders"] += 1
        city_stats[(country, city)]["revenue"] += rev

    country_customers_all: dict[str, int] = defaultdict(int)
    for c in customers:
        country_customers_all[(c.country or "Unknown").upper()] += 1

    countries: list[dict[str, Any]] = []
    for country, vals in sorted(country_stats.items(), key=lambda x: x[1]["revenue"], reverse=True):
        buyer_orders = country_cust_orders[country]
        active_buyers = len(buyer_orders)
        repeat_buyers = sum(1 for cnt in buyer_orders.values() if cnt >= 2)
        rev = round(vals["revenue"], 2)
        ord_cnt = vals["orders"]
        countries.append(
            {
                "country": country,
                "registered_customers": country_customers_all.get(country, active_buyers),
                "active_buyers": active_buyers,
                "orders": ord_cnt,
                "revenue": rev,
                "revenue_share_pct": round((rev / total_rev) * 100.0, 2) if total_rev > 0 else 0.0,
                "average_order_value": round(rev / max(ord_cnt, 1), 2),
                "repeat_buyer_rate_pct": round((repeat_buyers / max(active_buyers, 1)) * 100.0, 2),
            }
        )

    top_cities: list[dict[str, Any]] = []
    for (country, city), vals in sorted(city_stats.items(), key=lambda x: x[1]["revenue"], reverse=True)[:15]:
        rev = round(vals["revenue"], 2)
        ord_cnt = vals["orders"]
        top_cities.append(
            {
                "country": country,
                "city": city,
                "active_buyers": len(vals["customers"]),
                "orders": ord_cnt,
                "revenue": rev,
                "average_order_value": round(rev / max(ord_cnt, 1), 2),
            }
        )

    result = {
        "summary": {
            "total_countries": len(countries),
            "total_cities": len(city_stats),
            "top_country": countries[0]["country"] if countries else None,
            "top_country_share_pct": countries[0]["revenue_share_pct"] if countries else 0.0,
        },
        "countries": countries,
        "top_cities": top_cities,
    }
    cache.set(cache_key, result, ttl_seconds=120)
    return result
