"""Customer, order, payment, and shopping cart funnel services."""

from datetime import UTC, datetime

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.core.exceptions import ConflictError, NotFoundError, ValidationFailureError
from backend.core.mongo import doc_store
from backend.core.security import generate_secure_token
from backend.db.models.catalog import Inventory, InventoryMovement, Product
from backend.db.models.commerce import (
    CartActivity,
    Customer,
    Order,
    OrderItem,
    PaymentTransaction,
    ShoppingCart,
)
from backend.db.models.intelligence import MarketingCampaign
from backend.schemas.commerce import (
    CampaignCreate,
    CartEventRequest,
    CustomerCreate,
    CustomerUpdate,
    OrderCreate,
    OrderItemResponse,
    OrderResponse,
)
from backend.services.audit_service import create_notification, record_audit_log


def create_customer(db: Session, business_id: int, payload: CustomerCreate) -> Customer:
    """Create a new customer profile."""
    existing = (
        db.query(Customer)
        .filter(Customer.business_id == business_id, Customer.external_id == payload.external_id)
        .first()
    )
    if existing:
        raise ConflictError(f"Customer '{payload.external_id}' already exists.")

    customer = Customer(
        business_id=business_id,
        external_id=payload.external_id.strip(),
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        city=payload.city,
        country=payload.country,
        acquisition_channel=payload.acquisition_channel,
    )
    db.add(customer)
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(customer)
    return customer


def list_customers(
    db: Session,
    business_id: int,
    search: str | None = None,
    segment: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[Customer], int]:
    """Search and paginate customers."""
    query = db.query(Customer).filter(Customer.business_id == business_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Customer.full_name.ilike(pattern),
                Customer.email.ilike(pattern),
                Customer.external_id.ilike(pattern),
            )
        )
    if segment:
        query = query.filter(Customer.segment_label == segment)

    total = query.count()
    items = (
        query.order_by(Customer.lifetime_value.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def get_customer_by_id(db: Session, business_id: int, customer_id: int) -> Customer:
    """Fetch a single customer belonging to the business."""
    customer = (
        db.query(Customer)
        .filter(Customer.id == customer_id, Customer.business_id == business_id)
        .first()
    )
    if not customer:
        raise NotFoundError(f"Customer {customer_id} not found.")
    return customer


def update_customer(
    db: Session,
    business_id: int,
    customer_id: int,
    payload: CustomerUpdate,
    actor_user_id: int | None = None,
) -> Customer:
    """Update mutable customer contact fields or segment override and record audit log."""
    customer = get_customer_by_id(db, business_id, customer_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if field == "email" and value is not None:
            value = value.lower().strip()
        setattr(customer, field, value)

    record_audit_log(
        db,
        action="customer.updated",
        resource_type="customer",
        resource_id=str(customer.id),
        user_id=actor_user_id,
        business_id=business_id,
        details=updates,
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(customer)
    return customer


def to_order_response(order: Order) -> OrderResponse:
    """Serialize ORM Order + line items."""
    return OrderResponse(
        id=order.id,
        business_id=order.business_id,
        customer_id=order.customer_id,
        customer_name=order.customer.full_name if order.customer else None,
        order_number=order.order_number,
        status=order.status,
        subtotal_amount=round(order.subtotal_amount, 2),
        discount_amount=round(order.discount_amount, 2),
        tax_amount=round(order.tax_amount, 2),
        shipping_amount=round(order.shipping_amount, 2),
        total_amount=round(order.total_amount, 2),
        channel=order.channel,
        ordered_at=order.ordered_at,
        is_synthetic=order.is_synthetic,
        items=[
            OrderItemResponse(
                id=item.id,
                product_id=item.product_id,
                product_name=item.product.name if item.product else None,
                quantity=item.quantity,
                unit_price=item.unit_price,
                unit_cost=item.unit_cost,
                discount_amount=item.discount_amount,
                line_total=round(item.line_total, 2),
                is_returned=item.is_returned,
            )
            for item in order.items
        ],
    )


def create_order(
    db: Session,
    business_id: int,
    payload: OrderCreate,
    actor_user_id: int | None = None,
) -> Order:
    """Create an order, deduct inventory, record payment, and update customer LTV."""
    customer = (
        db.query(Customer)
        .filter(Customer.id == payload.customer_id, Customer.business_id == business_id)
        .first()
    )
    if not customer:
        raise NotFoundError("Customer not found.")

    subtotal = 0.0
    total_discount = 0.0
    order_items: list[OrderItem] = []

    for line in payload.items:
        product = (
            db.query(Product)
            .options(joinedload(Product.inventory))
            .filter(Product.id == line.product_id, Product.business_id == business_id)
            .first()
        )
        if not product:
            raise NotFoundError(f"Product ID {line.product_id} not found.")
        if product.inventory and product.inventory.quantity_on_hand < line.quantity:
            raise ValidationFailureError(
                f"Insufficient stock for {product.name} (available: {product.inventory.quantity_on_hand})."
            )

        gross = product.unit_price * line.quantity
        disc = min(line.discount_amount, gross)
        line_total = gross - disc
        subtotal += gross
        total_discount += disc

        order_items.append(
            OrderItem(
                product_id=product.id,
                quantity=line.quantity,
                unit_price=product.unit_price,
                unit_cost=product.cost_price,
                discount_amount=disc,
                line_total=line_total,
            )
        )

        if product.inventory:
            product.inventory.quantity_on_hand -= line.quantity
            db.add(
                InventoryMovement(
                    inventory_id=product.inventory.id,
                    change_qty=-line.quantity,
                    reason="order_fulfillment",
                )
            )
            if product.inventory.quantity_on_hand <= product.inventory.reorder_point:
                create_notification(
                    db,
                    business_id=business_id,
                    category="inventory_low_stock",
                    severity="warning",
                    title=f"Low Stock Alert: {product.name}",
                    message=f"Remaining stock: {product.inventory.quantity_on_hand} units.",
                )

    taxable = max(subtotal - total_discount, 0.0)
    tax_amount = round(taxable * payload.tax_rate, 2)
    total_amount = round(taxable + tax_amount + payload.shipping_amount, 2)
    now = datetime.now(UTC)

    order = Order(
        business_id=business_id,
        customer_id=customer.id,
        campaign_id=payload.campaign_id,
        order_number=f"ORD-{now.strftime('%Y%m%d')}-{generate_secure_token(4).upper()}",
        status="completed",
        subtotal_amount=round(subtotal, 2),
        discount_amount=round(total_discount, 2),
        tax_amount=tax_amount,
        shipping_amount=payload.shipping_amount,
        total_amount=total_amount,
        channel=payload.channel,
        ordered_at=now,
        items=order_items,
    )
    db.add(order)
    db.flush()

    db.add(
        PaymentTransaction(
            order_id=order.id,
            payment_method=payload.payment_method,
            status="succeeded",
            amount=total_amount,
            processed_at=now,
        )
    )

    customer.total_orders += 1
    customer.lifetime_value = round(customer.lifetime_value + total_amount, 2)
    customer.last_order_at = now

    record_audit_log(
        db,
        action="order.created",
        resource_type="order",
        resource_id=str(order.id),
        user_id=actor_user_id,
        business_id=business_id,
        details={"order_number": order.order_number, "total": total_amount},
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(order)
    return order


def list_orders(
    db: Session,
    business_id: int,
    status: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[Order], int]:
    """List orders with pagination and optional status filter."""
    query = (
        db.query(Order)
        .options(joinedload(Order.customer), joinedload(Order.items).joinedload(OrderItem.product))
        .filter(Order.business_id == business_id)
    )
    if status:
        query = query.filter(Order.status == status)
    total = query.count()
    items = (
        query.order_by(Order.ordered_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def get_customer_by_id(db: Session, business_id: int, customer_id: int) -> Customer:
    """Fetch a single customer belonging to the business."""
    customer = (
        db.query(Customer)
        .filter(Customer.id == customer_id, Customer.business_id == business_id)
        .first()
    )
    if not customer:
        raise NotFoundError(f"Customer {customer_id} not found.")
    return customer


def update_customer(
    db: Session,
    business_id: int,
    customer_id: int,
    payload: CustomerUpdate,
    actor_user_id: int | None = None,
) -> Customer:
    """Update mutable customer contact fields or segment override and record audit log."""
    customer = get_customer_by_id(db, business_id, customer_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if field == "email" and value is not None:
            value = value.lower().strip()
        setattr(customer, field, value)

    record_audit_log(
        db,
        action="customer.updated",
        resource_type="customer",
        resource_id=str(customer.id),
        user_id=actor_user_id,
        business_id=business_id,
        details=updates,
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(customer)
    return customer


def get_order_by_id(db: Session, business_id: int, order_id: int) -> Order:
    """Load single order with customer, line items, and payments."""
    order = (
        db.query(Order)
        .options(
            joinedload(Order.customer),
            joinedload(Order.items).joinedload(OrderItem.product),
            joinedload(Order.payments),
        )
        .filter(Order.id == order_id, Order.business_id == business_id)
        .first()
    )
    if not order:
        raise NotFoundError("Order not found.")
    return order


def update_order_status(
    db: Session,
    business_id: int,
    order_id: int,
    new_status: str,
    actor_user_id: int | None = None,
) -> Order:
    """Update order fulfillment status and log audit trail."""
    allowed = {"pending", "processing", "shipped", "completed", "cancelled", "refunded"}
    if new_status not in allowed:
        raise ValidationFailureError(f"Unsupported order status '{new_status}'.")
    order = get_order_by_id(db, business_id, order_id)
    prev_status = order.status
    order.status = new_status
    record_audit_log(
        db,
        action="order.status_updated",
        resource_type="order",
        resource_id=str(order.id),
        user_id=actor_user_id,
        business_id=business_id,
        details={"from": prev_status, "to": new_status},
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(order)
    return order


def process_order_item_return(
    db: Session,
    business_id: int,
    order_id: int,
    order_item_id: int,
    reason: str,
    restock: bool = True,
    actor_user_id: int | None = None,
) -> Order:
    """Mark an order line item as returned, optionally restock inventory, and record audit event."""
    order = get_order_by_id(db, business_id, order_id)
    target = next((item for item in order.items if item.id == order_item_id), None)
    if not target:
        raise NotFoundError("Order item not found.")
    if target.is_returned:
        raise ConflictError("Order item has already been returned.")

    target.is_returned = True
    target.return_reason = reason.strip()

    if restock:
        inv = (
            db.query(Inventory)
            .filter(Inventory.business_id == business_id, Inventory.product_id == target.product_id)
            .first()
        )
        if inv:
            inv.quantity_on_hand += target.quantity
            db.add(
                InventoryMovement(
                    inventory_id=inv.id,
                    change_qty=target.quantity,
                    reason="customer_return_restock",
                    reference_id=order.order_number,
                )
            )

    if all(i.is_returned for i in order.items):
        order.status = "refunded"

    record_audit_log(
        db,
        action="order.item_returned",
        resource_type="order_item",
        resource_id=str(target.id),
        user_id=actor_user_id,
        business_id=business_id,
        details={"order_id": order.id, "reason": target.return_reason, "restocked": restock},
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(order)
    return order


def list_payment_transactions(
    db: Session,
    business_id: int,
    status: str | None = None,
    limit: int = 100,
) -> list[dict]:
    """Return payment transaction ledger joined with order numbers."""
    query = (
        db.query(PaymentTransaction, Order.order_number)
        .join(Order, PaymentTransaction.order_id == Order.id)
        .filter(Order.business_id == business_id)
    )
    if status:
        query = query.filter(PaymentTransaction.status == status)
    rows = query.order_by(PaymentTransaction.processed_at.desc()).limit(limit).all()
    return [
        {
            "id": p.id,
            "order_id": p.order_id,
            "order_number": order_number,
            "payment_method": p.payment_method,
            "provider": p.provider,
            "status": p.status,
            "amount": round(p.amount, 2),
            "currency": p.currency,
            "failure_code": p.failure_code,
            "processed_at": p.processed_at,
        }
        for p, order_number in rows
    ]


def record_cart_event(db: Session, business_id: int, payload: CartEventRequest) -> ShoppingCart:
    """Upsert shopping cart session and record funnel activity."""
    cart = (
        db.query(ShoppingCart)
        .filter(
            ShoppingCart.business_id == business_id,
            ShoppingCart.session_token == payload.session_token,
        )
        .first()
    )
    if not cart:
        cart = ShoppingCart(
            business_id=business_id,
            customer_id=payload.customer_id,
            session_token=payload.session_token,
            status="active",
        )
        db.add(cart)
        db.flush()

    unit_price = 0.0
    if payload.product_id:
        product = (
            db.query(Product)
            .filter(Product.id == payload.product_id, Product.business_id == business_id)
            .first()
        )
        if product:
            unit_price = product.unit_price
            if payload.event_type == "view":
                product.view_count += 1

    if payload.event_type == "add_to_cart":
        cart.item_count += payload.quantity
        cart.estimated_value = round(cart.estimated_value + unit_price * payload.quantity, 2)
    elif payload.event_type == "remove":
        cart.item_count = max(0, cart.item_count - payload.quantity)
        cart.estimated_value = max(0.0, round(cart.estimated_value - unit_price * payload.quantity, 2))
    elif payload.event_type == "abandon":
        cart.status = "abandoned"
        cart.abandoned_stage = cart.abandoned_stage or "cart"
    elif payload.event_type == "payment_fail":
        cart.status = "abandoned"
        cart.abandoned_stage = "payment"
    elif payload.event_type == "purchase":
        cart.status = "converted"

    db.add(
        CartActivity(
            cart_id=cart.id,
            product_id=payload.product_id,
            event_type=payload.event_type,
            quantity=payload.quantity,
            unit_price=unit_price,
        )
    )
    doc_store.insert_one(
        "cart_events",
        {
            "business_id": business_id,
            "session_token": payload.session_token,
            "customer_id": payload.customer_id,
            "product_id": payload.product_id,
            "event_type": payload.event_type,
            "quantity": payload.quantity,
        },
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(cart)
    return cart


def create_campaign(db: Session, business_id: int, payload: CampaignCreate) -> MarketingCampaign:
    """Create a marketing campaign."""
    campaign = MarketingCampaign(
        business_id=business_id,
        name=payload.name.strip(),
        channel=payload.channel,
        budget=payload.budget,
        spend=payload.spend,
        discount_percent=payload.discount_percent,
        impressions=payload.impressions,
        clicks=payload.clicks,
        conversions=payload.conversions,
        attributed_revenue=payload.attributed_revenue,
        start_date=payload.start_date,
        end_date=payload.end_date,
        status=payload.status,
    )
    db.add(campaign)
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(campaign)
    return campaign


def list_campaigns(db: Session, business_id: int) -> list[MarketingCampaign]:
    """List marketing campaigns for a business."""
    return (
        db.query(MarketingCampaign)
        .filter(MarketingCampaign.business_id == business_id)
        .order_by(MarketingCampaign.start_date.desc())
        .all()
    )

