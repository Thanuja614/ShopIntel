"""Sales anomaly detection, What-If business simulator, and automated executive insights."""

from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sqlalchemy.orm import Session

from analytics.business_analytics import (
    get_business_dashboard,
    get_cart_and_funnel_analytics,
    get_inventory_analytics,
    get_marketing_analytics,
)
from analytics.competitor_intelligence import get_competitor_intelligence
from analytics.customer_intelligence import analyze_customers
from analytics.returns_analytics import get_returns_and_refund_analytics
from backend.db.models.commerce import Order
from ml_engine.churn_predictor import predict_customer_churn
from ml_engine.trend_predictor import predict_shopping_trends


def detect_sales_anomalies(db: Session, business_id: int) -> Dict[str, Any]:
    """Detect unusual daily revenue spikes or drops using Z-score and IsolationForest."""
    orders = db.query(Order).filter(Order.business_id == business_id).order_by(Order.ordered_at.asc()).all()
    if len(orders) < 10:
        return {"summary": {"total_days": len(orders), "anomaly_count": 0}, "anomalies": [], "daily_series": []}

    df = pd.DataFrame(
        [{"date": pd.Timestamp(o.ordered_at).tz_localize(None).normalize(), "revenue": float(o.total_amount)} for o in orders]
    )
    daily = df.groupby("date", as_index=False).agg(revenue=("revenue", "sum"), orders=("revenue", "count"))
    full_range = pd.date_range(daily["date"].min(), daily["date"].max(), freq="D")
    daily = pd.DataFrame({"date": full_range}).merge(daily, on="date", how="left").fillna(0.0)

    mean_rev = float(daily["revenue"].mean())
    std_rev = max(float(daily["revenue"].std()), 1.0)
    daily["z_score"] = (daily["revenue"] - mean_rev) / std_rev

    iso = IsolationForest(contamination=0.04, random_state=42)
    iso_labels = iso.fit_predict(daily[["revenue", "orders"]])
    daily["is_anomaly"] = (iso_labels == -1) | (daily["z_score"].abs() >= 2.2)

    anomalies: List[Dict[str, Any]] = []
    for _, row in daily[daily["is_anomaly"]].iterrows():
        direction = "Spike" if row["revenue"] >= mean_rev else "Drop"
        anomalies.append(
            {
                "date": row["date"].strftime("%Y-%m-%d"),
                "revenue": round(float(row["revenue"]), 2),
                "orders": int(row["orders"]),
                "z_score": round(float(row["z_score"]), 2),
                "direction": direction,
                "explanation": (
                    f"Revenue {direction.lower()} of ${row['revenue']:.2f} vs ${mean_rev:.2f} daily average "
                    f"(z={row['z_score']:.2f})."
                ),
            }
        )

    anomalies.sort(key=lambda x: abs(x["z_score"]), reverse=True)
    series = [
        {
            "date": row["date"].strftime("%Y-%m-%d"),
            "revenue": round(float(row["revenue"]), 2),
            "is_anomaly": bool(row["is_anomaly"]),
        }
        for _, row in daily.tail(90).iterrows()
    ]

    return {
        "summary": {
            "total_days": int(len(daily)),
            "mean_daily_revenue": round(mean_rev, 2),
            "anomaly_count": len(anomalies),
        },
        "anomalies": anomalies[:20],
        "daily_series": series,
    }


def simulate_what_if_scenario(
    db: Session,
    business_id: int,
    price_change_pct: float = 0.0,
    discount_pct: float = 0.0,
    marketing_budget_change_pct: float = 0.0,
    price_elasticity: float = -1.35,
) -> Dict[str, Any]:
    """Model hypothetical revenue, orders, gross profit, and ROI using historical baselines."""
    dash = get_business_dashboard(db, business_id)
    mkt = get_marketing_analytics(db, business_id)
    kpis = dash["kpis"]

    base_revenue = max(float(kpis["total_revenue"]), 1.0)
    base_orders = max(int(kpis["total_orders"]), 1)
    base_margin_pct = float(kpis["gross_margin_pct"]) / 100.0
    base_profit = base_revenue * base_margin_pct
    base_spend = float(mkt["summary"]["total_spend"])
    blended_roas = (float(mkt["summary"]["total_attributed_revenue"]) / base_spend) if base_spend > 0 else 3.2

    # Net effective price factor combines list price change and promotional discount
    effective_price_factor = max(0.3, (1.0 + price_change_pct / 100.0) * (1.0 - discount_pct / 100.0))
    net_price_delta = effective_price_factor - 1.0

    # Demand multiplier from price elasticity + diminishing-returns marketing spend lift
    demand_multiplier = max(0.25, 1.0 + price_elasticity * net_price_delta)
    marketing_delta_spend = base_spend * (marketing_budget_change_pct / 100.0)
    marketing_lift_rev = marketing_delta_spend * blended_roas * (0.85 if marketing_budget_change_pct > 0 else 1.0)

    proj_orders = max(1, int(round(base_orders * demand_multiplier * (1.0 + max(-0.2, marketing_budget_change_pct / 400.0)))))
    proj_revenue = round(max(0.0, base_revenue * effective_price_factor * demand_multiplier + marketing_lift_rev), 2)

    # Cost of goods scales with unit volume (demand_multiplier), not price
    base_cogs = base_revenue * (1.0 - base_margin_pct)
    proj_cogs = base_cogs * (proj_orders / base_orders)
    proj_spend = max(0.0, base_spend + marketing_delta_spend)
    proj_gross_profit = round(proj_revenue - proj_cogs - marketing_delta_spend, 2)
    proj_margin_pct = round(((proj_revenue - proj_cogs) / max(proj_revenue, 1.0)) * 100.0, 2)

    return {
        "assumptions": {
            "price_elasticity": price_elasticity,
            "historical_blended_roas": round(blended_roas, 2),
            "baseline_gross_margin_pct": round(base_margin_pct * 100.0, 2),
            "note": "Estimates use constant-elasticity demand sensitivity and diminishing-returns ROAS.",
        },
        "inputs": {
            "price_change_pct": price_change_pct,
            "discount_pct": discount_pct,
            "marketing_budget_change_pct": marketing_budget_change_pct,
        },
        "baseline": {
            "revenue": round(base_revenue, 2),
            "orders": base_orders,
            "gross_profit": round(base_profit, 2),
            "marketing_spend": round(base_spend, 2),
        },
        "projected": {
            "revenue": proj_revenue,
            "orders": proj_orders,
            "gross_profit": proj_gross_profit,
            "gross_margin_pct": proj_margin_pct,
            "marketing_spend": round(proj_spend, 2),
            "revenue_delta_pct": round(((proj_revenue - base_revenue) / base_revenue) * 100.0, 2),
            "profit_delta_pct": round(((proj_gross_profit - base_profit) / max(base_profit, 1.0)) * 100.0, 2),
        },
    }


def generate_automated_insights(db: Session, business_id: int) -> List[Dict[str, Any]]:
    """Synthesize evidence-backed executive insights and actions across sales, customers, inventory, returns, and market position."""
    dash = get_business_dashboard(db, business_id)
    cust = analyze_customers(db, business_id)
    trends = predict_shopping_trends(db, business_id)
    churn = predict_customer_churn(db, business_id)
    inv = get_inventory_analytics(db, business_id)
    funnel = get_cart_and_funnel_analytics(db, business_id)
    anomalies = detect_sales_anomalies(db, business_id)
    returns = get_returns_and_refund_analytics(db, business_id)
    competitors = get_competitor_intelligence(db, business_id)

    insights: List[Dict[str, Any]] = []
    kpis = dash["kpis"]

    insights.append(
        {
            "domain": "sales",
            "category": "Revenue Growth",
            "severity": "positive" if kpis["revenue_growth_pct"] >= 0 else "warning",
            "metric_label": "Period Growth",
            "metric_value": f"{kpis['revenue_growth_pct']:+.1f}%",
            "title": f"Revenue trend is {kpis['revenue_growth_pct']:+.1f}% period-over-period",
            "summary": (
                f"Total revenue reached ${kpis['total_revenue']:,.2f} across {kpis['total_orders']} orders "
                f"(AOV ${kpis['average_order_value']:.2f}, gross margin {kpis['gross_margin_pct']:.1f}%)."
            ),
            "recommended_action": "Scale top-converting channels and bundle high-margin products to protect AOV.",
        }
    )

    if trends["emerging_products"]:
        top_trend = trends["emerging_products"][0]
        insights.append(
            {
                "domain": "trends",
                "category": "Emerging Trend",
                "severity": "positive",
                "metric_label": "45d Demand Lift",
                "metric_value": f"{top_trend['demand_growth_pct']:+.1f}%",
                "title": f"Surging demand detected for {top_trend['name']}",
                "summary": (
                    f"{top_trend['name']} grew {top_trend['demand_growth_pct']:+.1f}% over the last 45 days "
                    f"with {top_trend['predicted_next_30d_units']} units projected next 30 days."
                ),
                "recommended_action": "Feature this SKU in homepage recommendations and verify safety stock.",
            }
        )

    high_risk = churn.get("model_metrics", {}).get("high_risk_count", 0)
    if high_risk > 0:
        insights.append(
            {
                "domain": "customers",
                "category": "Churn Risk",
                "severity": "warning",
                "metric_label": "High-Risk Buyers",
                "metric_value": str(high_risk),
                "title": f"{high_risk} customers flagged at high churn risk",
                "summary": (
                    f"Repeat purchase rate is {cust['summary']['repeat_purchase_rate_pct']:.1f}% "
                    f"(avg CLV ${cust['summary']['avg_clv']:,.2f}). Targeted win-back outreach protects recurring revenue."
                ),
                "recommended_action": "Trigger automated win-back email campaign with a 10-15% loyalty incentive.",
            }
        )

    low_count = inv["summary"]["low_stock_count"]
    if low_count > 0:
        first_sku = inv["low_stock_alerts"][0]
        insights.append(
            {
                "domain": "inventory",
                "category": "Inventory Alert",
                "severity": "critical",
                "metric_label": "SKUs Below Threshold",
                "metric_value": str(low_count),
                "title": f"{low_count} SKUs require immediate restocking",
                "summary": (
                    f"Highest urgency: {first_sku['name']} ({first_sku['quantity_on_hand']} units left, "
                    f"{first_sku['days_of_supply']} days of supply). Suggested restock: {first_sku['suggested_restock_qty']} units."
                ),
                "recommended_action": "Approve purchase orders for low-stock SKUs to prevent stockout revenue loss.",
            }
        )

    ret_rate = returns["summary"]["overall_return_rate_pct"]
    refund_amt = returns["summary"]["total_refund_amount"]
    if returns["summary"]["returned_units"] > 0:
        top_reason = returns["reason_breakdown"][0]["reason"] if returns["reason_breakdown"] else "Unspecified"
        insights.append(
            {
                "domain": "returns",
                "category": "Returns & Refunds",
                "severity": "warning" if ret_rate >= 5.0 else "info",
                "metric_label": "Return Rate",
                "metric_value": f"{ret_rate:.1f}%",
                "title": f"Return rate at {ret_rate:.1f}% (${refund_amt:,.2f} refunded)",
                "summary": (
                    f"Leading return driver is '{top_reason}'. "
                    f"{returns['summary']['flagged_customers']} customers show elevated return velocity."
                ),
                "recommended_action": "Clarify product specifications on top-returned SKUs and review flagged accounts.",
            }
        )

    if competitors["summary"]["tracked_listings"] > 0:
        idx = competitors["summary"]["avg_price_index"]
        oos_ops = competitors["summary"]["stockout_opportunities"]
        insights.append(
            {
                "domain": "pricing",
                "category": "Competitive Position",
                "severity": "positive" if idx <= 102.0 else "warning",
                "metric_label": "Market Price Index",
                "metric_value": f"{idx:.1f}",
                "title": f"Catalog priced at {idx:.1f} market index ({oos_ops} competitor stockouts)",
                "summary": (
                    f"{competitors['summary']['cheaper_than_market_pct']:.1f}% of tracked SKUs match or beat competitor pricing across "
                    f"{competitors['summary']['competitors_count']} rivals."
                ),
                "recommended_action": "Capture margin on competitor stockout SKUs and test targeted price parity where gaps exceed 10%.",
            }
        )

    ab_rate = funnel["summary"]["abandonment_rate_pct"]
    rec_rev = funnel["summary"]["recoverable_revenue"]
    if ab_rate > 35:
        insights.append(
            {
                "domain": "sales",
                "category": "Cart Abandonment",
                "severity": "warning",
                "metric_label": "Abandonment Rate",
                "metric_value": f"{ab_rate:.1f}%",
                "title": f"Cart abandonment at {ab_rate:.1f}% (${rec_rev:,.2f} recoverable)",
                "summary": f"{funnel['summary']['abandoned_carts']} carts were abandoned across checkout/payment steps.",
                "recommended_action": "Enable 1-hour cart recovery reminders and audit payment retry flows.",
            }
        )

    if anomalies["summary"]["anomaly_count"] > 0:
        top_anom = anomalies["anomalies"][0]
        insights.append(
            {
                "domain": "sales",
                "category": "Sales Anomaly",
                "severity": "info",
                "metric_label": "Z-Score",
                "metric_value": f"{top_anom['z_score']:+.2f}",
                "title": f"Unusual {top_anom['direction'].lower()} detected on {top_anom['date']}",
                "summary": top_anom["explanation"],
                "recommended_action": "Review campaign launch logs or stockout events on that date.",
            }
        )

    return insights

