"""Catalog, supplier, product, and inventory API endpoints."""


from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, require_roles
from backend.db.models.auth import User
from backend.db.session import get_db
from backend.schemas.commerce import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    InventoryAdjustRequest,
    ProductCreate,
    ProductResponse,
    ProductUpdate,
    SupplierCreate,
    SupplierResponse,
    SupplierUpdate,
)
from backend.schemas.common import MessageResponse, PaginatedResponse
from backend.services.catalog_service import (
    adjust_inventory,
    archive_product,
    create_category,
    create_product,
    create_supplier,
    get_product_price_history,
    list_categories,
    list_inventory_movements,
    list_products,
    list_suppliers,
    to_product_response,
    update_category,
    update_product,
    update_supplier,
)

router = APIRouter(prefix="/catalog", tags=["Catalog & Inventory"])


@router.get("/categories", response_model=list[CategoryResponse])
def get_categories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CategoryResponse]:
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


@router.patch("/categories/{category_id}", response_model=CategoryResponse)
def patch_category(
    category_id: int,
    payload: CategoryUpdate,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff")),
    db: Session = Depends(get_db),
) -> CategoryResponse:
    """Update product category name or description."""
    cat = update_category(
        db,
        current_user.business_id or 1,
        category_id,
        payload,
        actor_user_id=current_user.id,
    )
    return CategoryResponse.model_validate(cat)


@router.get("/suppliers", response_model=list[SupplierResponse])
def get_suppliers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SupplierResponse]:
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


@router.patch("/suppliers/{supplier_id}", response_model=SupplierResponse)
def patch_supplier(
    supplier_id: int,
    payload: SupplierUpdate,
    current_user: User = Depends(require_roles("admin", "business_owner", "staff")),
    db: Session = Depends(get_db),
) -> SupplierResponse:
    """Update supplier contact details, lead time, or reliability score."""
    sup = update_supplier(
        db,
        current_user.business_id or 1,
        supplier_id,
        payload,
        actor_user_id=current_user.id,
    )
    return SupplierResponse.model_validate(sup)


@router.get("/products", response_model=PaginatedResponse[ProductResponse])
def get_products(
    search: str | None = Query(default=None),
    category_id: int | None = Query(default=None),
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


@router.delete("/products/{product_id}", response_model=MessageResponse)
def soft_archive_product(
    product_id: int,
    current_user: User = Depends(require_roles("admin", "business_owner")),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Soft-archive a product SKU."""
    product = archive_product(db, current_user.business_id or 1, product_id, actor_user_id=current_user.id)
    return MessageResponse(message=f"Product '{product.sku}' archived.")


@router.get("/products/{product_id}/price-history")
def product_price_history(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return historical price changes for a product SKU."""
    return get_product_price_history(db, current_user.business_id or 1, product_id)


@router.get("/inventory/movements")
def inventory_movements_ledger(
    product_id: int | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=300),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return immutable inventory stock movement ledger."""
    return list_inventory_movements(db, current_user.business_id or 1, product_id=product_id, limit=limit)

