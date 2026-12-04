"""Business, customer, product, cart funnel, inventory, and marketing analytics endpoints."""

from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from analytics.business_analytics import (
    compare_business_periods,
    get_business_dashboard,
    get_cart_and_funnel_analytics,
    get_inventory_analytics,
    get_marketing_analytics,
    get_product_performance,
)
from analytics.customer_intelligence import analyze_customers, get_customer_purchase_history
from backend.api.deps import get_current_user
from backend.db.models.auth import User
from backend.db.session import get_db

router = APIRouter(prefix="/analytics", tags=["Business & Behavioral Analytics"])


@router.get("/dashboard")
def business_dashboard(
    start_date: Optional[datetime] = Query(default=None),
    end_date: Optional[datetime] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return executive dashboard KPIs, monthly/yearly trends, and channel attribution."""
    return get_business_dashboard(db, current_user.business_id or 1, start_date=start_date, end_date=end_date)


@router.get("/comparison")
def period_comparison(
    days: int = Query(default=30, ge=7, le=180),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Compare current N-day window against the previous N-day window."""
    return compare_business_periods(db, current_user.business_id or 1, days=days)


@router.get("/customers")
def customer_behavior(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return RFM segmentation, smart K-Means clusters, CLV, and retention cohorts."""
    return analyze_customers(db, current_user.business_id or 1)


@router.get("/customers/{customer_id}/history")
def customer_history(
    customer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return purchase history for a specific customer."""
    return get_customer_purchase_history(db, current_user.business_id or 1, customer_id)


@router.get("/products")
def product_performance(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return best-selling, least-performing, category, conversion, return, and profit analytics."""
    return get_product_performance(db, current_user.business_id or 1)


@router.get("/cart-funnel")
def cart_funnel(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return shopping cart abandonment, purchase funnel, and failed payment metrics."""
    return get_cart_and_funnel_analytics(db, current_user.business_id or 1)


@router.get("/inventory")
def inventory_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return inventory monitoring, turnover, low-stock alerts, overstock, and restock suggestions."""
    return get_inventory_analytics(db, current_user.business_id or 1)


@router.get("/marketing")
def marketing_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return campaign ROI, ROAS, CAC, CTR, and discount impact analysis."""
    return get_marketing_analytics(db, current_user.business_id or 1)

