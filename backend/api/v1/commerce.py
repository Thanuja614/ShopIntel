"""Customers, orders, shopping cart events, and marketing campaign API endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, require_roles
from backend.db.models.auth import User
from backend.db.session import get_db
from backend.schemas.commerce import (
    CampaignCreate,
    CampaignResponse,
    CartEventRequest,
    CustomerCreate,
    CustomerResponse,
    OrderCreate,
    OrderResponse,
)
from backend.schemas.common import MessageResponse, PaginatedResponse
from backend.services.commerce_service import (
    create_campaign,
    create_customer,
    create_order,
    list_campaigns,
    list_customers,
    list_orders,
    record_cart_event,
    to_order_response,
)

router = APIRouter(prefix="/commerce", tags=["Customers, Orders & Campaigns"])


@router.get("/customers", response_model=PaginatedResponse[CustomerResponse])
def get_customers(
    search: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CustomerResponse]:
    """List and filter customers."""
    items, total = list_customers(
        db,
        current_user.business_id or 1,
        search=search,
        segment=segment,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse[CustomerResponse](
        items=[CustomerResponse.model_validate(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/customers", response_model=CustomerResponse, status_code=201)
def add_customer(
    payload: CustomerCreate,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff", "analyst")),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    """Create a new customer profile."""
    customer = create_customer(db, current_user.business_id or 1, payload)
    return CustomerResponse.model_validate(customer)


@router.get("/orders", response_model=PaginatedResponse[OrderResponse])
def get_orders(
    status: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[OrderResponse]:
    """List paginated orders."""
    items, total = list_orders(
        db,
        current_user.business_id or 1,
        status=status,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse[OrderResponse](
        items=[to_order_response(o) for o in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/orders", response_model=OrderResponse, status_code=201)
def add_order(
    payload: OrderCreate,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff")),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Place an order with inventory deduction and payment recording."""
    order = create_order(
        db,
        current_user.business_id or 1,
        payload,
        actor_user_id=current_user.id,
    )
    return to_order_response(order)


@router.post("/cart-events", response_model=MessageResponse, status_code=201)
def track_cart_event(
    payload: CartEventRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Record a shopping cart funnel activity event."""
    cart = record_cart_event(db, current_user.business_id or 1, payload)
    return MessageResponse(
        message="Cart event recorded.",
        detail=f"cart_id={cart.id}, status={cart.status}, items={cart.item_count}",
    )


@router.get("/campaigns", response_model=List[CampaignResponse])
def get_campaigns(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[CampaignResponse]:
    """List marketing campaigns."""
    rows = list_campaigns(db, current_user.business_id or 1)
    return [CampaignResponse.model_validate(r) for r in rows]


@router.post("/campaigns", response_model=CampaignResponse, status_code=201)
def add_campaign(
    payload: CampaignCreate,
    current_user: User = Depends(require_roles("admin", "business_owner", "analyst")),
    db: Session = Depends(get_db),
) -> CampaignResponse:
    """Create a marketing campaign."""
    campaign = create_campaign(db, current_user.business_id or 1, payload)
    return CampaignResponse.model_validate(campaign)

