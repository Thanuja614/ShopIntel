"""Catalog, category, supplier, product, and inventory services."""

from datetime import UTC, datetime

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.core.exceptions import ConflictError, NotFoundError, ValidationFailureError
from backend.db.models.catalog import (
    Category,
    Inventory,
    InventoryMovement,
    Product,
    ProductPriceHistory,
    Supplier,
)
from backend.schemas.commerce import (
    CategoryCreate,
    CategoryUpdate,
    InventoryAdjustRequest,
    ProductCreate,
    ProductResponse,
    ProductUpdate,
    SupplierCreate,
    SupplierUpdate,
)
from backend.services.audit_service import create_notification, record_audit_log
from backend.services.auth_service import slugify


def create_category(db: Session, business_id: int, payload: CategoryCreate) -> Category:
    """Create a product category under a business."""
    slug = slugify(payload.name)
    existing = (
        db.query(Category)
        .filter(Category.business_id == business_id, Category.slug == slug)
        .first()
    )
    if existing:
        raise ConflictError(f"Category '{payload.name}' already exists.")

    category = Category(
        business_id=business_id,
        name=payload.name.strip(),
        slug=slug,
        description=payload.description,
        parent_id=payload.parent_id,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def list_categories(db: Session, business_id: int) -> list[Category]:
    """Return all categories for a business."""
    return (
        db.query(Category)
        .filter(Category.business_id == business_id)
        .order_by(Category.name.asc())
        .all()
    )


def update_category(
    db: Session,
    business_id: int,
    category_id: int,
    payload: CategoryUpdate,
    actor_user_id: int | None = None,
) -> Category:
    """Update category metadata and slug with uniqueness check."""
    category = (
        db.query(Category)
        .filter(Category.id == category_id, Category.business_id == business_id)
        .first()
    )
    if not category:
        raise NotFoundError(f"Category {category_id} not found.")

    updates = payload.model_dump(exclude_unset=True)
    if updates.get("name"):
        new_slug = slugify(updates["name"])
        conflict = (
            db.query(Category)
            .filter(
                Category.business_id == business_id,
                Category.slug == new_slug,
                Category.id != category_id,
            )
            .first()
        )
        if conflict:
            raise ConflictError(f"Category '{updates['name']}' already exists.")
        category.name = updates["name"].strip()
        category.slug = new_slug
    if "description" in updates:
        category.description = updates["description"]
    if "parent_id" in updates:
        category.parent_id = updates["parent_id"]

    record_audit_log(
        db,
        action="category.updated",
        resource_type="category",
        resource_id=str(category.id),
        user_id=actor_user_id,
        business_id=business_id,
        details=updates,
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(category)
    return category


def create_supplier(db: Session, business_id: int, payload: SupplierCreate) -> Supplier:
    """Create a supplier record."""
    supplier = Supplier(
        business_id=business_id,
        name=payload.name.strip(),
        contact_email=payload.contact_email,
        phone=payload.phone,
        lead_time_days=payload.lead_time_days,
        reliability_score=payload.reliability_score,
    )
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return supplier


def list_suppliers(db: Session, business_id: int) -> list[Supplier]:
    """Return all suppliers for a business."""
    return (
        db.query(Supplier)
        .filter(Supplier.business_id == business_id)
        .order_by(Supplier.name.asc())
        .all()
    )


def update_supplier(
    db: Session,
    business_id: int,
    supplier_id: int,
    payload: SupplierUpdate,
    actor_user_id: int | None = None,
) -> Supplier:
    """Update supplier SLA metrics or contact information."""
    supplier = (
        db.query(Supplier)
        .filter(Supplier.id == supplier_id, Supplier.business_id == business_id)
        .first()
    )
    if not supplier:
        raise NotFoundError(f"Supplier {supplier_id} not found.")

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if field == "name" and value:
            value = value.strip()
        setattr(supplier, field, value)

    record_audit_log(
        db,
        action="supplier.updated",
        resource_type="supplier",
        resource_id=str(supplier.id),
        user_id=actor_user_id,
        business_id=business_id,
        details=updates,
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(supplier)
    return supplier


def to_product_response(product: Product) -> ProductResponse:
    """Serialize ORM Product + joined Category and Inventory."""
    return ProductResponse(
        id=product.id,
        business_id=product.business_id,
        category_id=product.category_id,
        category_name=product.category.name if product.category else None,
        supplier_id=product.supplier_id,
        sku=product.sku,
        name=product.name,
        description=product.description,
        unit_price=product.unit_price,
        cost_price=product.cost_price,
        brand=product.brand,
        tags=product.tags,
        rating_avg=product.rating_avg,
        view_count=product.view_count,
        is_active=product.is_active,
        is_synthetic=product.is_synthetic,
        quantity_on_hand=product.inventory.quantity_on_hand if product.inventory else 0,
        reorder_point=product.inventory.reorder_point if product.inventory else 0,
    )


def create_product(
    db: Session,
    business_id: int,
    payload: ProductCreate,
    actor_user_id: int | None = None,
) -> Product:
    """Create a product SKU and initialize its inventory record."""
    existing = (
        db.query(Product)
        .filter(Product.business_id == business_id, Product.sku == payload.sku.strip())
        .first()
    )
    if existing:
        raise ConflictError(f"SKU '{payload.sku}' already exists.")

    category = (
        db.query(Category)
        .filter(Category.id == payload.category_id, Category.business_id == business_id)
        .first()
    )
    if not category:
        raise NotFoundError("Category not found for this business.")

    product = Product(
        business_id=business_id,
        category_id=payload.category_id,
        supplier_id=payload.supplier_id,
        sku=payload.sku.strip(),
        name=payload.name.strip(),
        description=payload.description,
        unit_price=payload.unit_price,
        cost_price=payload.cost_price,
        brand=payload.brand,
        tags=payload.tags,
    )
    db.add(product)
    db.flush()

    inv = Inventory(
        business_id=business_id,
        product_id=product.id,
        quantity_on_hand=payload.initial_stock,
        reorder_point=payload.reorder_point,
        reorder_quantity=max(payload.reorder_point * 2, 25),
        last_restocked_at=datetime.now(UTC),
    )
    db.add(inv)
    db.flush()

    if payload.initial_stock > 0:
        db.add(
            InventoryMovement(
                inventory_id=inv.id,
                change_qty=payload.initial_stock,
                reason="initial_stock",
                reference_id=product.sku,
            )
        )

    record_audit_log(
        db,
        action="product.created",
        resource_type="product",
        resource_id=str(product.id),
        user_id=actor_user_id,
        business_id=business_id,
        details={"sku": product.sku, "name": product.name},
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(product)
    return product


def list_products(
    db: Session,
    business_id: int,
    search: str | None = None,
    category_id: int | None = None,
    low_stock_only: bool = False,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[Product], int]:
    """Search and paginate products with inventory."""
    query = (
        db.query(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory))
        .filter(Product.business_id == business_id)
    )
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Product.name.ilike(pattern),
                Product.sku.ilike(pattern),
                Product.brand.ilike(pattern),
            )
        )
    if category_id is not None:
        query = query.filter(Product.category_id == category_id)
    if low_stock_only:
        query = query.join(Inventory).filter(Inventory.quantity_on_hand <= Inventory.reorder_point)

    total = query.count()
    items = (
        query.order_by(Product.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def update_product(
    db: Session,
    business_id: int,
    product_id: int,
    payload: ProductUpdate,
) -> Product:
    """Update product attributes."""
    product = (
        db.query(Product)
        .options(joinedload(Product.category), joinedload(Product.inventory))
        .filter(Product.id == product_id, Product.business_id == business_id)
        .first()
    )
    if not product:
        raise NotFoundError("Product not found.")

    updates = payload.model_dump(exclude_none=True)
    if "unit_price" in updates and float(updates["unit_price"]) != float(product.unit_price):
        db.add(
            ProductPriceHistory(
                business_id=business_id,
                product_id=product.id,
                old_price=float(product.unit_price),
                new_price=float(updates["unit_price"]),
                change_reason="catalog_update",
            )
        )

    for field, value in updates.items():
        setattr(product, field, value)

    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(product)
    return product


def adjust_inventory(
    db: Session,
    business_id: int,
    payload: InventoryAdjustRequest,
    actor_user_id: int | None = None,
) -> Inventory:
    """Apply an inventory quantity adjustment and trigger low-stock alert if needed."""
    inv = (
        db.query(Inventory)
        .filter(Inventory.business_id == business_id, Inventory.product_id == payload.product_id)
        .first()
    )
    if not inv:
        raise NotFoundError("Inventory record not found for product.")

    new_qty = inv.quantity_on_hand + payload.change_qty
    if new_qty < 0:
        raise ValidationFailureError("Inventory quantity cannot drop below zero.")

    inv.quantity_on_hand = new_qty
    if payload.change_qty > 0:
        inv.last_restocked_at = datetime.now(UTC)
    if payload.reorder_point is not None:
        inv.reorder_point = payload.reorder_point
    if payload.reorder_quantity is not None:
        inv.reorder_quantity = payload.reorder_quantity

    db.add(
        InventoryMovement(
            inventory_id=inv.id,
            change_qty=payload.change_qty,
            reason=payload.reason,
        )
    )

    if inv.quantity_on_hand <= inv.reorder_point:
        prod = db.query(Product).filter(Product.id == inv.product_id).first()
        create_notification(
            db,
            business_id=business_id,
            category="inventory_low_stock",
            severity="warning",
            title=f"Low Stock Alert: {prod.name if prod else inv.product_id}",
            message=f"Stock is {inv.quantity_on_hand} units (reorder threshold: {inv.reorder_point}).",
        )

    record_audit_log(
        db,
        action="inventory.adjusted",
        resource_type="inventory",
        resource_id=str(inv.id),
        user_id=actor_user_id,
        business_id=business_id,
        details={"product_id": inv.product_id, "change_qty": payload.change_qty, "new_qty": new_qty},
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(inv)
    return inv


def archive_product(
    db: Session,
    business_id: int,
    product_id: int,
    actor_user_id: int | None = None,
) -> Product:
    """Soft-archive a product SKU so historical orders stay intact."""
    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.business_id == business_id)
        .first()
    )
    if not product:
        raise NotFoundError("Product not found.")
    product.is_active = False
    record_audit_log(
        db,
        action="product.archived",
        resource_type="product",
        resource_id=str(product.id),
        user_id=actor_user_id,
        business_id=business_id,
        details={"sku": product.sku},
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(product)
    return product


def get_product_price_history(
    db: Session,
    business_id: int,
    product_id: int,
) -> list[dict]:
    """Return chronological price change history for a single product."""
    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.business_id == business_id)
        .first()
    )
    if not product:
        raise NotFoundError("Product not found.")
    rows = (
        db.query(ProductPriceHistory)
        .filter(
            ProductPriceHistory.business_id == business_id,
            ProductPriceHistory.product_id == product_id,
        )
        .order_by(ProductPriceHistory.recorded_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "product_id": r.product_id,
            "old_price": round(r.old_price, 2),
            "new_price": round(r.new_price, 2),
            "change_reason": r.change_reason,
            "recorded_at": r.recorded_at,
        }
        for r in rows
    ]


def list_inventory_movements(
    db: Session,
    business_id: int,
    product_id: int | None = None,
    limit: int = 100,
) -> list[dict]:
    """Return immutable inventory movement ledger entries."""
    query = (
        db.query(InventoryMovement, Inventory.product_id, Product.sku, Product.name)
        .join(Inventory, InventoryMovement.inventory_id == Inventory.id)
        .join(Product, Inventory.product_id == Product.id)
        .filter(Inventory.business_id == business_id)
    )
    if product_id is not None:
        query = query.filter(Inventory.product_id == product_id)
    rows = query.order_by(InventoryMovement.created_at.desc()).limit(limit).all()
    return [
        {
            "id": mov.id,
            "product_id": pid,
            "sku": sku,
            "product_name": pname,
            "change_qty": mov.change_qty,
            "reason": mov.reason,
            "reference_id": mov.reference_id,
            "created_at": mov.created_at,
        }
        for mov, pid, sku, pname in rows
    ]

