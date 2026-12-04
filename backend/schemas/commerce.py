"""Core e-commerce domain schemas (products, customers, orders, inventory, carts, campaigns)."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CategoryCreate(BaseModel):
    """Create product category."""

    name: str = Field(..., min_length=2, max_length=120)
    description: Optional[str] = None
    parent_id: Optional[int] = None


class CategoryResponse(BaseModel):
    """Product category response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    name: str
    slug: str
    description: Optional[str] = None
    parent_id: Optional[int] = None


class SupplierCreate(BaseModel):
    """Create supplier."""

    name: str = Field(..., min_length=2, max_length=160)
    contact_email: Optional[EmailStr] = None
    phone: Optional[str] = None
    lead_time_days: int = Field(default=7, ge=1, le=180)
    reliability_score: float = Field(default=0.95, ge=0.0, le=1.0)


class SupplierResponse(BaseModel):
    """Supplier details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    name: str
    contact_email: Optional[str] = None
    phone: Optional[str] = None
    lead_time_days: int
    reliability_score: float


class ProductCreate(BaseModel):
    """Create product SKU with initial inventory."""

    sku: str = Field(..., min_length=2, max_length=80)
    name: str = Field(..., min_length=2, max_length=200)
    category_id: int
    supplier_id: Optional[int] = None
    description: Optional[str] = None
    unit_price: float = Field(..., gt=0)
    cost_price: float = Field(..., ge=0)
    brand: Optional[str] = None
    tags: Optional[str] = None
    initial_stock: int = Field(default=50, ge=0)
    reorder_point: int = Field(default=15, ge=0)


class ProductUpdate(BaseModel):
    """Update product fields."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    category_id: Optional[int] = None
    supplier_id: Optional[int] = None
    description: Optional[str] = None
    unit_price: Optional[float] = Field(default=None, gt=0)
    cost_price: Optional[float] = Field(default=None, ge=0)
    brand: Optional[str] = None
    tags: Optional[str] = None
    is_active: Optional[bool] = None


class ProductResponse(BaseModel):
    """Product catalog item with stock snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    category_id: int
    category_name: Optional[str] = None
    supplier_id: Optional[int] = None
    sku: str
    name: str
    description: Optional[str] = None
    unit_price: float
    cost_price: float
    brand: Optional[str] = None
    tags: Optional[str] = None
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
    reorder_point: Optional[int] = Field(default=None, ge=0)
    reorder_quantity: Optional[int] = Field(default=None, ge=1)


class CustomerCreate(BaseModel):
    """Create customer record."""

    external_id: str = Field(..., min_length=2, max_length=80)
    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    city: Optional[str] = None
    country: str = "US"
    acquisition_channel: str = "organic"


class CustomerResponse(BaseModel):
    """Customer summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    external_id: str
    full_name: str
    email: str
    city: Optional[str] = None
    country: str
    acquisition_channel: str
    segment_label: Optional[str] = None
    lifetime_value: float
    total_orders: int
    last_order_at: Optional[datetime] = None
    is_synthetic: bool


class OrderItemInput(BaseModel):
    """Order line item creation payload."""

    product_id: int
    quantity: int = Field(..., ge=1, le=1000)
    discount_amount: float = Field(default=0.0, ge=0.0)


class OrderCreate(BaseModel):
    """Create order with line items and payment method."""

    customer_id: int
    items: List[OrderItemInput] = Field(..., min_length=1)
    campaign_id: Optional[int] = None
    channel: str = "web"
    payment_method: str = "credit_card"
    shipping_amount: float = Field(default=0.0, ge=0.0)
    tax_rate: float = Field(default=0.08, ge=0.0, le=0.5)


class OrderItemResponse(BaseModel):
    """Order line item output."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: Optional[str] = None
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
    customer_name: Optional[str] = None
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
    items: List[OrderItemResponse] = []


class CartEventRequest(BaseModel):
    """Record a cart funnel activity event."""

    session_token: str = Field(..., min_length=4, max_length=120)
    customer_id: Optional[int] = None
    product_id: Optional[int] = None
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

