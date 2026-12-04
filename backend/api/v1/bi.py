"""Business Intelligence Workspace: multi-KPI comparisons and saved analytics views."""

from datetime import datetime
import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from analytics.business_analytics import (
    compare_business_periods,
    get_business_dashboard,
    get_cart_and_funnel_analytics,
    get_inventory_analytics,
    get_marketing_analytics,
)
from analytics.competitor_intelligence import get_competitor_intelligence
from analytics.customer_intelligence import analyze_customers
from analytics.returns_analytics import get_returns_and_refund_analytics
from analytics.supplier_analytics import get_supplier_performance
from backend.api.deps import get_current_user, require_roles
from backend.core.exceptions import NotFoundError
from backend.db.models.auth import User
from backend.db.models.intelligence import SavedAnalyticsView
from backend.db.session import get_db
from backend.schemas.common import MessageResponse

router = APIRouter(prefix="/bi", tags=["Business Intelligence Workspace"])


class SavedViewCreate(BaseModel):
    """Create a saved BI workspace view."""

    name: str = Field(..., min_length=2, max_length=160)
    module_key: str = Field(default="bi_workspace", max_length=80)
    description: Optional[str] = Field(default=None, max_length=300)
    filters: Dict[str, Any] = Field(default_factory=dict)
    kpis: List[str] = Field(default_factory=list)


@router.get("/kpi-comparison")
def kpi_comparison(
    days: int = Query(default=30, ge=7, le=365),
    category: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    start_date: Optional[datetime] = Query(default=None),
    end_date: Optional[datetime] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Compute a unified multi-KPI executive comparison matrix across all ShopIntel domains."""
    biz_id = current_user.business_id or 1
    dash = get_business_dashboard(
        db,
        biz_id,
        start_date=start_date,
        end_date=end_date,
        category=category,
        segment=segment,
    )
    comp = compare_business_periods(db, biz_id, days=min(days, 180))
    cust = analyze_customers(db, biz_id)
    inv = get_inventory_analytics(db, biz_id)
    mkt = get_marketing_analytics(db, biz_id)
    ret = get_returns_and_refund_analytics(db, biz_id)
    sup = get_supplier_performance(db, biz_id)
    competitors = get_competitor_intelligence(db, biz_id, category=category)
    funnel = get_cart_and_funnel_analytics(db, biz_id)

    kpis = dash["kpis"]
    available_metrics = [
        {"key": "total_revenue", "label": "Total Revenue", "value": kpis["total_revenue"], "unit": "USD", "delta_pct": comp["deltas_pct"]["revenue"]},
        {"key": "total_orders", "label": "Total Orders", "value": kpis["total_orders"], "unit": "count", "delta_pct": comp["deltas_pct"]["orders"]},
        {"key": "average_order_value", "label": "Average Order Value", "value": kpis["average_order_value"], "unit": "USD", "delta_pct": comp["deltas_pct"]["average_order_value"]},
        {"key": "gross_margin_pct", "label": "Gross Margin", "value": kpis["gross_margin_pct"], "unit": "%", "delta_pct": None},
        {"key": "repeat_purchase_rate_pct", "label": "Repeat Purchase Rate", "value": cust["summary"]["repeat_purchase_rate_pct"], "unit": "%", "delta_pct": None},
        {"key": "avg_clv", "label": "Avg Customer LTV", "value": cust["summary"]["avg_clv"], "unit": "USD", "delta_pct": None},
        {"key": "checkout_conversion_pct", "label": "Checkout Conversion", "value": funnel["summary"]["checkout_conversion_pct"], "unit": "%", "delta_pct": None},
        {"key": "return_rate_pct", "label": "Product Return Rate", "value": ret["summary"]["overall_return_rate_pct"], "unit": "%", "delta_pct": None},
        {"key": "overall_roi_pct", "label": "Marketing ROI", "value": mkt["summary"]["overall_roi_pct"], "unit": "%", "delta_pct": None},
        {"key": "avg_turnover_ratio", "label": "Inventory Turnover", "value": inv["summary"]["avg_turnover_ratio"], "unit": "x", "delta_pct": None},
        {"key": "avg_reliability_pct", "label": "Supplier Reliability", "value": sup["summary"]["avg_reliability_pct"], "unit": "%", "delta_pct": None},
        {"key": "competitor_price_index", "label": "Competitor Price Index", "value": competitors["summary"]["avg_price_index"], "unit": "idx", "delta_pct": None},
    ]

    return {
        "filters": {"days": days, "category": category, "segment": segment},
        "metrics": available_metrics,
        "monthly_series": dash["monthly_sales"],
        "channel_breakdown": dash["channel_breakdown"],
    }


@router.get("/views")
def list_saved_views(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    """List saved BI workspace views."""
    rows = (
        db.query(SavedAnalyticsView)
        .filter(SavedAnalyticsView.business_id == (current_user.business_id or 1))
        .order_by(SavedAnalyticsView.created_at.desc())
        .all()
    )
    return [
        {
            "id": v.id,
            "name": v.name,
            "module_key": v.module_key,
            "description": v.description,
            "filters": json.loads(v.filters_json),
            "kpis": json.loads(v.kpis_json),
            "created_at": v.created_at,
        }
        for v in rows
    ]


@router.post("/views", status_code=201)
def create_saved_view(
    payload: SavedViewCreate,
    current_user: User = Depends(require_roles("admin", "business_owner", "analyst")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Save a custom BI workspace view."""
    view = SavedAnalyticsView(
        business_id=current_user.business_id or 1,
        user_id=current_user.id,
        name=payload.name.strip(),
        module_key=payload.module_key,
        description=payload.description,
        filters_json=json.dumps(payload.filters),
        kpis_json=json.dumps(payload.kpis),
    )
    db.add(view)
    db.commit()
    db.refresh(view)
    return {
        "id": view.id,
        "name": view.name,
        "module_key": view.module_key,
        "description": view.description,
        "filters": payload.filters,
        "kpis": payload.kpis,
        "created_at": view.created_at,
    }


@router.delete("/views/{view_id}", response_model=MessageResponse)
def delete_saved_view(
    view_id: int,
    current_user: User = Depends(require_roles("admin", "business_owner", "analyst")),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete a saved BI workspace view."""
    view = (
        db.query(SavedAnalyticsView)
        .filter(
            SavedAnalyticsView.id == view_id,
            SavedAnalyticsView.business_id == (current_user.business_id or 1),
        )
        .first()
    )
    if not view:
        raise NotFoundError("Saved analytics view not found.")
    db.delete(view)
    db.commit()
    return MessageResponse(message="Saved view deleted.")

