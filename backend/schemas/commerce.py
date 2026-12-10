"""Core e-commerce domain schemas (products, customers, orders, inventory, carts, campaigns)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CategoryCreate(BaseModel):
    """Create product category."""

    name: str = Field(..., min_length=2, max_length=120)
    description: str | None = None
    parent_id: int | None = None


class CategoryUpdate(BaseModel):
    """Update product category metadata."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = None
    parent_id: int | None = None


class CategoryResponse(BaseModel):
    """Product category response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    name: str
    slug: str
    description: str | None = None
    parent_id: int | None = None


class SupplierCreate(BaseModel):
    """Create supplier."""

    name: str = Field(..., min_length=2, max_length=160)
    contact_email: EmailStr | None = None
    phone: str | None = None
    lead_time_days: int = Field(default=7, ge=1, le=180)
    reliability_score: float = Field(default=0.95, ge=0.0, le=1.0)


class SupplierUpdate(BaseModel):
    """Update supplier contact info, lead time, or reliability score."""

    name: str | None = Field(default=None, min_length=2, max_length=160)
    contact_email: EmailStr | None = None
    phone: str | None = None
    lead_time_days: int | None = Field(default=None, ge=1, le=180)
    reliability_score: float | None = Field(default=None, ge=0.0, le=1.0)


class SupplierResponse(BaseModel):
    """Supplier details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    name: str
    contact_email: str | None = None
    phone: str | None = None
    lead_time_days: int
    reliability_score: float


class ProductCreate(BaseModel):
    """Create product SKU with initial inventory."""

    sku: str = Field(..., min_length=2, max_length=80)
    name: str = Field(..., min_length=2, max_length=200)
    category_id: int
    supplier_id: int | None = None
    description: str | None = None
    unit_price: float = Field(..., gt=0)
    cost_price: float = Field(..., ge=0)
    brand: str | None = None
    tags: str | None = None
    initial_stock: int = Field(default=50, ge=0)
    reorder_point: int = Field(default=15, ge=0)


class ProductUpdate(BaseModel):
    """Update product fields."""

    name: str | None = Field(default=None, min_length=2, max_length=200)
    category_id: int | None = None
    supplier_id: int | None = None
    description: str | None = None
    unit_price: float | None = Field(default=None, gt=0)
    cost_price: float | None = Field(default=None, ge=0)
    brand: str | None = None
    tags: str | None = None
    is_active: bool | None = None


class ProductResponse(BaseModel):
    """Product catalog item with stock snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    category_id: int
    category_name: str | None = None
    supplier_id: int | None = None
    sku: str
    name: str
    description: str | None = None
    unit_price: float
    cost_price: float
    brand: str | None = None
    tags: str | None = None
    rating_avg: float
    view_count: int
    is_active: bool
    is_synthetic: bool
    quantity_on_hand: int = 0
    reorder_point: int = 0


class InventoryAdjustRequest(BaseModel):
    """Adjust inventory stock level."""

    product_id: int
    change_qty: int
    reason: str = Field(..., min_length=2, max_length=80)
    reorder_point: int | None = Field(default=None, ge=0)
    reorder_quantity: int | None = Field(default=None, ge=1)


class CustomerCreate(BaseModel):
    """Create customer record."""

    external_id: str = Field(..., min_length=2, max_length=80)
    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    city: str | None = None
    country: str = "US"
    acquisition_channel: str = "organic"


class CustomerUpdate(BaseModel):
    """Update customer profile attributes or segment label."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    email: EmailStr | None = None
    city: str | None = None
    country: str | None = None
    segment_label: str | None = Field(default=None, max_length=60)


class CustomerResponse(BaseModel):
    """Customer summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    external_id: str
    full_name: str
    email: str
    city: str | None = None
    country: str
    acquisition_channel: str
    segment_label: str | None = None
    lifetime_value: float
    total_orders: int
    last_order_at: datetime | None = None
    is_synthetic: bool


class OrderItemInput(BaseModel):
    """Order line item creation payload."""

    product_id: int
    quantity: int = Field(..., ge=1, le=1000)
    discount_amount: float = Field(default=0.0, ge=0.0)


class OrderCreate(BaseModel):
    """Create order with line items and payment method."""

    customer_id: int
    items: list[OrderItemInput] = Field(..., min_length=1)
    campaign_id: int | None = None
    channel: str = "web"
    payment_method: str = "credit_card"
    shipping_amount: float = Field(default=0.0, ge=0.0)
    tax_rate: float = Field(default=0.08, ge=0.0, le=0.5)


class OrderItemResponse(BaseModel):
    """Order line item output."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: str | None = None
    quantity: int
    unit_price: float
    unit_cost: float
    discount_amount: float
    line_total: float
    is_returned: bool


class OrderResponse(BaseModel):
    """Order summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    customer_id: int
    customer_name: str | None = None
    order_number: str
    status: str
    subtotal_amount: float
    discount_amount: float
    tax_amount: float
    shipping_amount: float
    total_amount: float
    channel: str
    ordered_at: datetime
    is_synthetic: bool
    items: list[OrderItemResponse] = []


class CartEventRequest(BaseModel):
    """Record a cart funnel activity event."""

    session_token: str = Field(..., min_length=4, max_length=120)
    customer_id: int | None = None
    product_id: int | None = None
    event_type: str = Field(..., pattern="^(view|add_to_cart|remove|checkout_start|payment_fail|purchase|abandon)$")
    quantity: int = Field(default=1, ge=1)


class CampaignCreate(BaseModel):
    """Create marketing campaign."""

    name: str = Field(..., min_length=2, max_length=160)
    channel: str = Field(..., min_length=2, max_length=80)
    budget: float = Field(..., gt=0)
    spend: float = Field(default=0.0, ge=0)
    discount_percent: float = Field(default=0.0, ge=0, le=90)
    impressions: int = Field(default=0, ge=0)
    clicks: int = Field(default=0, ge=0)
    conversions: int = Field(default=0, ge=0)
    attributed_revenue: float = Field(default=0.0, ge=0)
    start_date: datetime
    end_date: datetime
    status: str = "active"


class CampaignUpdate(BaseModel):
    """Update marketing campaign budget, performance metrics, or lifecycle status."""

    status: str | None = Field(default=None, pattern="^(draft|active|paused|completed)$")
    budget: float | None = Field(default=None, gt=0)
    spend: float | None = Field(default=None, ge=0)
    discount_percent: float | None = Field(default=None, ge=0, le=90)
    impressions: int | None = Field(default=None, ge=0)
    clicks: int | None = Field(default=None, ge=0)
    conversions: int | None = Field(default=None, ge=0)
    attributed_revenue: float | None = Field(default=None, ge=0)


class CampaignResponse(BaseModel):
    """Marketing campaign record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    name: str
    channel: str
    budget: float
    spend: float
    discount_percent: float
    impressions: int
    clicks: int
    conversions: int
    attributed_revenue: float
    start_date: datetime
    end_date: datetime
    status: str
    is_synthetic: bool

