"""Catalog, supplier, product, and inventory API endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, require_roles
from backend.db.models.auth import User
from backend.db.session import get_db
from backend.schemas.commerce import (
    CategoryCreate,
    CategoryResponse,
    InventoryAdjustRequest,
    ProductCreate,
    ProductResponse,
    ProductUpdate,
    SupplierCreate,
    SupplierResponse,
)
from backend.schemas.common import MessageResponse, PaginatedResponse
from backend.services.catalog_service import (
    adjust_inventory,
    create_category,
    create_product,
    create_supplier,
    list_categories,
    list_products,
    list_suppliers,
    to_product_response,
    update_product,
)

router = APIRouter(prefix="/catalog", tags=["Catalog & Inventory"])


@router.get("/categories", response_model=List[CategoryResponse])
def get_categories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[CategoryResponse]:
    """List all product categories for the user's business."""
    rows = list_categories(db, current_user.business_id or 1)
    return [CategoryResponse.model_validate(row) for row in rows]


@router.post("/categories", response_model=CategoryResponse, status_code=201)
def add_category(
    payload: CategoryCreate,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff")),
    db: Session = Depends(get_db),
) -> CategoryResponse:
    """Create a new product category."""
    cat = create_category(db, current_user.business_id or 1, payload)
    return CategoryResponse.model_validate(cat)


@router.get("/suppliers", response_model=List[SupplierResponse])
def get_suppliers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[SupplierResponse]:
    """List suppliers."""
    rows = list_suppliers(db, current_user.business_id or 1)
    return [SupplierResponse.model_validate(row) for row in rows]


@router.post("/suppliers", response_model=SupplierResponse, status_code=201)
def add_supplier(
    payload: SupplierCreate,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff")),
    db: Session = Depends(get_db),
) -> SupplierResponse:
    """Create a new supplier."""
    sup = create_supplier(db, current_user.business_id or 1, payload)
    return SupplierResponse.model_validate(sup)


@router.get("/products", response_model=PaginatedResponse[ProductResponse])
def get_products(
    search: Optional[str] = Query(default=None),
    category_id: Optional[int] = Query(default=None),
    low_stock_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProductResponse]:
    """Search and paginate products with current stock levels."""
    items, total = list_products(
        db,
        current_user.business_id or 1,
        search=search,
        category_id=category_id,
        low_stock_only=low_stock_only,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse[ProductResponse](
        items=[to_product_response(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/products", response_model=ProductResponse, status_code=201)
def add_product(
    payload: ProductCreate,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff")),
    db: Session = Depends(get_db),
) -> ProductResponse:
    """Create a product SKU and initialize inventory."""
    product = create_product(
        db,
        current_user.business_id or 1,
        payload,
        actor_user_id=current_user.id,
    )
    return to_product_response(product)


@router.patch("/products/{product_id}", response_model=ProductResponse)
def patch_product(
    product_id: int,
    payload: ProductUpdate,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff")),
    db: Session = Depends(get_db),
) -> ProductResponse:
    """Update product pricing or metadata."""
    product = update_product(db, current_user.business_id or 1, product_id, payload)
    return to_product_response(product)


@router.post("/inventory/adjust", response_model=MessageResponse)
def adjust_product_inventory(
    payload: InventoryAdjustRequest,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff")),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Adjust inventory stock levels and record ledger movement."""
    inv = adjust_inventory(
        db,
        current_user.business_id or 1,
        payload,
        actor_user_id=current_user.id,
    )
    return MessageResponse(
        message="Inventory updated successfully.",
        detail=f"product_id={inv.product_id}, quantity_on_hand={inv.quantity_on_hand}",
    )

