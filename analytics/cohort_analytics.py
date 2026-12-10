"""Monthly customer acquisition cohort retention and revenue retention matrix."""

from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from backend.core.cache import cache
from backend.db.models.commerce import Order


def get_cohort_retention_matrix(
    db: Session,
    business_id: int,
    max_months: int = 7,
) -> dict[str, Any]:
    """Compute monthly buyer acquisition cohorts and retention percentages across M0..Mn."""
    cache_key = f"analytics:{business_id}:cohorts:{max_months}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    orders = db.query(Order).filter(Order.business_id == business_id).all()
    if not orders:
        return {"cohorts": [], "average_retention_curve": [], "summary": {"total_cohorts": 0}}

    df = pd.DataFrame(
        [
            {
                "customer_id": o.customer_id,
                "order_month": pd.Timestamp(o.ordered_at).tz_localize(None).to_period("M"),
                "revenue": float(o.total_amount),
            }
            for o in orders
        ]
    )

    first_month = df.groupby("customer_id")["order_month"].min().rename("cohort_month")
    df = df.join(first_month, on="customer_id")
    df["period_offset"] = (df["order_month"] - df["cohort_month"]).apply(lambda p: int(p.n))
    df = df[(df["period_offset"] >= 0) & (df["period_offset"] < max_months)]

    cohort_counts = (
        df.groupby(["cohort_month", "period_offset"])["customer_id"]
        .nunique()
        .unstack(fill_value=0)
        .sort_index()
    )
    cohort_rev = (
        df.groupby(["cohort_month", "period_offset"])["revenue"]
        .sum()
        .unstack(fill_value=0.0)
        .sort_index()
    )

    cohorts: list[dict[str, Any]] = []
    offset_pcts: dict[int, list[float]] = {i: [] for i in range(max_months)}

    for cohort_period, row in cohort_counts.tail(8).iterrows():
        base_size = int(row.get(0, 0))
        if base_size == 0:
            continue
        periods: list[dict[str, Any]] = []
        for idx in range(max_months):
            if idx in row.index:
                cnt = int(row[idx])
                pct = round((cnt / base_size) * 100.0, 1)
                rev = round(float(cohort_rev.loc[cohort_period].get(idx, 0.0)), 2)
                offset_pcts[idx].append(pct)
                periods.append({"month_offset": idx, "customers": cnt, "retention_pct": pct, "revenue": rev})
        cohorts.append(
            {
                "cohort": str(cohort_period),
                "cohort_size": base_size,
                "periods": periods,
            }
        )

    avg_curve = [
        {
            "month_label": f"M{idx}",
            "month_offset": idx,
            "avg_retention_pct": round(sum(vals) / len(vals), 1) if vals else 0.0,
        }
        for idx, vals in offset_pcts.items()
        if vals
    ]

    m1_avg = next((x["avg_retention_pct"] for x in avg_curve if x["month_offset"] == 1), 0.0)
    m3_avg = next((x["avg_retention_pct"] for x in avg_curve if x["month_offset"] == 3), 0.0)

    result = {
        "summary": {
            "total_cohorts": len(cohorts),
            "avg_m1_retention_pct": m1_avg,
            "avg_m3_retention_pct": m3_avg,
        },
        "average_retention_curve": avg_curve,
        "cohorts": cohorts,
    }
    cache.set(cache_key, result, ttl_seconds=180)
    return result
