"""Business, customer, product, cart funnel, inventory, and marketing analytics endpoints."""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from analytics.business_analytics import (
    compare_business_periods,
    get_business_dashboard,
    get_cart_and_funnel_analytics,
    get_inventory_analytics,
    get_marketing_analytics,
    get_product_performance,
)
from analytics.cart_recovery import get_cart_recovery_opportunities
from analytics.channel_attribution import get_channel_attribution_analytics
from analytics.cohort_analytics import get_cohort_retention_matrix
from analytics.competitor_intelligence import (
    create_competitor_listing,
    get_competitor_intelligence,
)
from analytics.customer_intelligence import (
    analyze_customers,
    get_customer_purchase_history,
)
from analytics.lifecycle_analytics import get_product_lifecycle
from analytics.pricing_analytics import get_smart_pricing_analytics
from analytics.regional_analytics import get_geography_analytics
from analytics.returns_analytics import get_returns_and_refund_analytics
from analytics.supplier_analytics import get_supplier_performance
from backend.api.deps import get_current_user, require_roles
from backend.db.models.auth import User
from backend.db.session import get_db

router = APIRouter(prefix="/analytics", tags=["Business & Behavioral Analytics"])


class CompetitorCreate(BaseModel):
    """Register a tracked competitor product."""

    product_id: int | None = None
    competitor_name: str = Field(..., min_length=2, max_length=120)
    competitor_sku: str = Field(..., min_length=2, max_length=80)
    product_name: str = Field(..., min_length=2, max_length=200)
    category_name: str = Field(..., min_length=2, max_length=120)
    competitor_price: float = Field(..., gt=0)
    promo_price: float | None = Field(default=None, gt=0)
    rating_avg: float = Field(default=4.2, ge=1.0, le=5.0)
    review_count: int = Field(default=0, ge=0)
    market_tier: str = Field(default="mid_market", max_length=40)
    availability_status: str = Field(default="in_stock", pattern="^(in_stock|out_of_stock)$")


@router.get("/dashboard")
def business_dashboard(
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    category: str | None = Query(default=None),
    segment: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return executive dashboard KPIs, monthly/yearly trends, filters, and recent activity."""
    return get_business_dashboard(
        db,
        current_user.business_id or 1,
        start_date=start_date,
        end_date=end_date,
        category=category,
        segment=segment,
    )


@router.get("/comparison")
def period_comparison(
    days: int = Query(default=30, ge=7, le=180),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Compare current N-day window against the previous N-day window."""
    return compare_business_periods(db, current_user.business_id or 1, days=days)


@router.get("/customers")
def customer_behavior(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return RFM segmentation, smart K-Means clusters, CLV, and retention cohorts."""
    return analyze_customers(db, current_user.business_id or 1)


@router.get("/customers/{customer_id}/history")
def customer_history(
    customer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return purchase history for a specific customer."""
    return get_customer_purchase_history(db, current_user.business_id or 1, customer_id)


@router.get("/products")
def product_performance(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return best-selling, least-performing, category, conversion, return, and profit analytics."""
    return get_product_performance(db, current_user.business_id or 1)


@router.get("/cart-funnel")
def cart_funnel(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return shopping cart abandonment, purchase funnel, and failed payment metrics."""
    return get_cart_and_funnel_analytics(db, current_user.business_id or 1)


@router.get("/inventory")
def inventory_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return inventory monitoring, turnover, low-stock alerts, overstock, and restock suggestions."""
    return get_inventory_analytics(db, current_user.business_id or 1)


@router.get("/marketing")
def marketing_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return campaign ROI, ROAS, CAC, CTR, and discount impact analysis."""
    return get_marketing_analytics(db, current_user.business_id or 1)


@router.get("/competitors")
def competitor_intelligence(
    competitor_name: str | None = Query(default=None),
    category: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return competitor pricing, category price index, and market positioning analysis."""
    return get_competitor_intelligence(
        db,
        current_user.business_id or 1,
        competitor_name=competitor_name,
        category=category,
    )


@router.post("/competitors", status_code=201)
def add_competitor_product(
    payload: CompetitorCreate,
    current_user: User = Depends(require_roles("admin", "business_owner", "analyst")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Track a new competitor product listing."""
    rec = create_competitor_listing(db, current_user.business_id or 1, payload.model_dump())
    return {"id": rec.id, "competitor_name": rec.competitor_name, "competitor_sku": rec.competitor_sku}


@router.get("/pricing")
def smart_pricing_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return discount effectiveness, price sensitivity, price history, and suggested pricing."""
    return get_smart_pricing_analytics(db, current_user.business_id or 1)


@router.get("/lifecycle")
def product_lifecycle(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return SKU lifecycle classification (Introduction, Growth, Maturity, Decline)."""
    return get_product_lifecycle(db, current_user.business_id or 1)


@router.get("/returns")
def returns_and_refunds(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return product return rates, refund totals, reasons, and fraud indicators."""
    return get_returns_and_refund_analytics(db, current_user.business_id or 1)


@router.get("/suppliers")
def supplier_performance(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return supplier lead times, reliability scoring, purchase cost, and delay risks."""
    return get_supplier_performance(db, current_user.business_id or 1)


@router.get("/cohorts")
def cohort_retention(
    max_months: int = Query(default=7, ge=3, le=12),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return monthly acquisition cohort retention matrix and curve."""
    return get_cohort_retention_matrix(db, current_user.business_id or 1, max_months=max_months)


@router.get("/cart-recovery")
def cart_recovery_opportunities(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return stock-validated abandoned cart recovery queue and SKU-level recovery opportunity."""
    return get_cart_recovery_opportunities(db, current_user.business_id or 1)


@router.get("/geography")
def regional_geography_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return revenue, order count, AOV, and repeat buyer rate across countries and top cities."""
    return get_geography_analytics(db, current_user.business_id or 1)


@router.get("/channels")
def channel_attribution_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return channel revenue share, gross margin, AOV, and discount dependency."""
    return get_channel_attribution_analytics(db, current_user.business_id or 1)

