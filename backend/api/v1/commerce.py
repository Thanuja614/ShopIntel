"""Customers, orders, shopping cart events, and marketing campaign API endpoints."""


from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, require_roles
from backend.db.models.auth import User
from backend.db.session import get_db
from backend.schemas.commerce import (
    CampaignCreate,
    CampaignResponse,
    CampaignUpdate,
    CartEventRequest,
    CustomerCreate,
    CustomerResponse,
    CustomerUpdate,
    OrderCreate,
    OrderResponse,
)
from backend.schemas.common import MessageResponse, PaginatedResponse
from backend.services.commerce_service import (
    create_campaign,
    create_customer,
    create_order,
    get_customer_by_id,
    get_order_by_id,
    list_campaigns,
    list_customers,
    list_orders,
    list_payment_transactions,
    process_order_item_return,
    record_cart_event,
    to_order_response,
    update_campaign,
    update_customer,
    update_order_status,
)

router = APIRouter(prefix="/commerce", tags=["Customers, Orders & Campaigns"])


@router.get("/customers", response_model=PaginatedResponse[CustomerResponse])
def get_customers(
    search: str | None = Query(default=None),
    segment: str | None = Query(default=None),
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


@router.get("/customers/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    """Retrieve a single customer profile."""
    customer = get_customer_by_id(db, current_user.business_id or 1, customer_id)
    return CustomerResponse.model_validate(customer)


@router.patch("/customers/{customer_id}", response_model=CustomerResponse)
def patch_customer(
    customer_id: int,
    payload: CustomerUpdate,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff")),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    """Update customer profile attributes or manual segment label."""
    customer = update_customer(
        db,
        current_user.business_id or 1,
        customer_id,
        payload,
        actor_user_id=current_user.id,
    )
    return CustomerResponse.model_validate(customer)


@router.get("/orders", response_model=PaginatedResponse[OrderResponse])
def get_orders(
    status: str | None = Query(default=None),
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


class OrderStatusPatch(BaseModel):
    """Order status update payload."""

    status: str = Field(..., pattern="^(pending|processing|shipped|completed|cancelled|refunded)$")


class OrderItemReturnRequest(BaseModel):
    """Process return for an order line item."""

    order_item_id: int
    reason: str = Field(..., min_length=2, max_length=120)
    restock: bool = True


@router.get("/orders/{order_id}", response_model=OrderResponse)
def get_order_detail(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Get full details of a single order."""
    order = get_order_by_id(db, current_user.business_id or 1, order_id)
    return to_order_response(order)


@router.patch("/orders/{order_id}/status", response_model=OrderResponse)
def patch_order_status(
    order_id: int,
    payload: OrderStatusPatch,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff")),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Update order fulfillment status."""
    order = update_order_status(
        db,
        current_user.business_id or 1,
        order_id,
        payload.status,
        actor_user_id=current_user.id,
    )
    return to_order_response(order)


@router.post("/orders/{order_id}/return", response_model=OrderResponse)
def return_order_item(
    order_id: int,
    payload: OrderItemReturnRequest,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff")),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Process a line-item return and optionally restock inventory."""
    order = process_order_item_return(
        db,
        current_user.business_id or 1,
        order_id,
        payload.order_item_id,
        payload.reason,
        restock=payload.restock,
        actor_user_id=current_user.id,
    )
    return to_order_response(order)


@router.get("/payments")
def get_payments_ledger(
    status: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=300),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """List recent payment transactions."""
    return list_payment_transactions(db, current_user.business_id or 1, status=status, limit=limit)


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


@router.get("/campaigns", response_model=list[CampaignResponse])
def get_campaigns(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CampaignResponse]:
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


@router.patch("/campaigns/{campaign_id}", response_model=CampaignResponse)
def patch_campaign(
    campaign_id: int,
    payload: CampaignUpdate,
    current_user: User = Depends(require_roles("admin", "business_owner", "analyst")),
    db: Session = Depends(get_db),
) -> CampaignResponse:
    """Update marketing campaign budget, metrics, or active/paused status."""
    campaign = update_campaign(
        db,
        current_user.business_id or 1,
        campaign_id,
        payload,
        actor_user_id=current_user.id,
    )
    return CampaignResponse.model_validate(campaign)

