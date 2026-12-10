"""Dataset upload, validation, column mapping, preprocessing, quality monitoring, and versioning."""

import csv
import json
from io import BytesIO, StringIO
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session, joinedload

from backend.core.cache import cache
from backend.core.config import get_settings
from backend.core.exceptions import ValidationFailureError
from backend.core.mongo import doc_store
from backend.db.models.catalog import Category, Inventory, Product
from backend.db.models.commerce import Customer, Order
from backend.db.models.intelligence import (
    CompetitorProduct,
    DataProcessingLog,
    UploadedDataset,
)
from backend.services.audit_service import create_notification, record_audit_log
from backend.services.auth_service import slugify

TARGET_REQUIRED_COLUMNS: dict[str, list[str]] = {
    "products": ["sku", "name", "unit_price"],
    "customers": ["external_id", "full_name", "email"],
    "competitors": ["competitor_name", "competitor_sku", "product_name", "category_name", "competitor_price"],
}


def _read_dataframe(filename: str, raw_bytes: bytes) -> pd.DataFrame:
    """Parse CSV, Excel, or JSON bytes into a pandas DataFrame."""
    lower = filename.lower()
    if lower.endswith(".csv"):
        return pd.read_csv(BytesIO(raw_bytes))
    if lower.endswith((".xlsx", ".xls")):
        return pd.read_excel(BytesIO(raw_bytes))
    if lower.endswith(".json"):
        data = json.loads(raw_bytes.decode("utf-8"))
        if isinstance(data, dict) and "records" in data:
            data = data["records"]
        return pd.DataFrame(data)
    raise ValidationFailureError("Unsupported file format. Upload CSV, XLSX, or JSON.")


def inspect_data_quality(df: pd.DataFrame, required_cols: list[str]) -> dict[str, Any]:
    """Compute missing-value, duplicate, type-inconsistency, and quality score metrics."""
    row_count = len(df)
    col_count = len(df.columns)
    missing_by_col = {str(col): int(df[col].isna().sum()) for col in df.columns}
    missing_cells = int(sum(missing_by_col.values()))
    duplicate_rows = int(df.duplicated().sum()) if row_count > 0 else 0
    missing_required = [col for col in required_cols if col not in df.columns]

    total_cells = max(row_count * max(col_count, 1), 1)
    completeness = max(0.0, 1.0 - (missing_cells / total_cells))
    uniqueness = max(0.0, 1.0 - (duplicate_rows / max(row_count, 1)))
    schema_score = 1.0 if not missing_required else max(0.0, 1.0 - len(missing_required) / max(len(required_cols), 1))
    quality_score = round((completeness * 0.4 + uniqueness * 0.3 + schema_score * 0.3) * 100.0, 2)

    issues: list[str] = []
    if missing_required:
        issues.append(f"Missing required columns: {', '.join(missing_required)}")
    if missing_cells > 0:
        issues.append(f"Detected {missing_cells} missing cell values across dataset.")
    if duplicate_rows > 0:
        issues.append(f"Detected {duplicate_rows} duplicate rows.")

    return {
        "row_count": row_count,
        "column_count": col_count,
        "columns": [str(c) for c in df.columns],
        "missing_by_column": missing_by_col,
        "missing_cell_count": missing_cells,
        "duplicate_count": duplicate_rows,
        "missing_required_columns": missing_required,
        "quality_score": quality_score,
        "issues": issues,
    }


def ingest_dataset_file(
    db: Session,
    business_id: int,
    user_id: int | None,
    filename: str,
    raw_bytes: bytes,
    target_entity: str,
    column_mapping: dict[str, str] | None = None,
    missing_strategy: str = "drop_required",
    is_synthetic: bool = False,
) -> UploadedDataset:
    """Validate, preprocess, import, and version-track an uploaded dataset."""
    settings = get_settings()
    if len(raw_bytes) > settings.max_upload_mb * 1024 * 1024:
        raise ValidationFailureError(f"File exceeds {settings.max_upload_mb} MB limit.")

    if target_entity not in TARGET_REQUIRED_COLUMNS:
        raise ValidationFailureError(
            f"Unsupported target entity '{target_entity}'. Allowed: {', '.join(TARGET_REQUIRED_COLUMNS)}"
        )

    df = _read_dataframe(filename, raw_bytes)
    if column_mapping:
        df = df.rename(columns=column_mapping)
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    required = TARGET_REQUIRED_COLUMNS[target_entity]
    quality_report = inspect_data_quality(df, required)
    if quality_report["missing_required_columns"]:
        raise ValidationFailureError(
            f"Dataset missing required columns after mapping: {quality_report['missing_required_columns']}"
        )

    cleaned = df.drop_duplicates().copy()
    if missing_strategy == "drop_required":
        cleaned = cleaned.dropna(subset=required)
    elif missing_strategy == "fill_defaults":
        for col in cleaned.columns:
            if pd.api.types.is_numeric_dtype(cleaned[col]):
                cleaned[col] = cleaned[col].fillna(0)
            else:
                cleaned[col] = cleaned[col].fillna("Unknown")

    imported_count = 0
    if target_entity == "products":
        default_cat = db.query(Category).filter(Category.business_id == business_id).first()
        if not default_cat:
            default_cat = Category(business_id=business_id, name="Imported Catalog", slug="imported-catalog")
            db.add(default_cat)
            db.flush()

        cat_cache = {c.name.lower(): c for c in db.query(Category).filter(Category.business_id == business_id).all()}
        for _, row in cleaned.iterrows():
            sku = str(row["sku"]).strip()
            name = str(row["name"]).strip()
            price = float(row["unit_price"])
            if not sku or not name or price <= 0:
                continue
            cost = float(row.get("cost_price", round(price * 0.58, 2)) or round(price * 0.58, 2))
            stock = int(float(row.get("stock", 40) or 40))
            cat_name = str(row.get("category", "")).strip()
            cat = cat_cache.get(cat_name.lower()) if cat_name else default_cat
            if cat is None and cat_name:
                cat = Category(business_id=business_id, name=cat_name, slug=slugify(cat_name))
                db.add(cat)
                db.flush()
                cat_cache[cat_name.lower()] = cat

            existing = (
                db.query(Product)
                .filter(Product.business_id == business_id, Product.sku == sku)
                .first()
            )
            if existing:
                existing.name = name
                existing.unit_price = price
                existing.cost_price = cost
                imported_count += 1
            else:
                prod = Product(
                    business_id=business_id,
                    category_id=cat.id,
                    sku=sku,
                    name=name,
                    unit_price=price,
                    cost_price=cost,
                    brand=str(row.get("brand", "ShopIntel"))[:120],
                    is_synthetic=is_synthetic,
                )
                db.add(prod)
                db.flush()
                db.add(Inventory(business_id=business_id, product_id=prod.id, quantity_on_hand=max(stock, 0)))
                imported_count += 1

    elif target_entity == "customers":
        for _, row in cleaned.iterrows():
            ext_id = str(row["external_id"]).strip()
            full_name = str(row["full_name"]).strip()
            email = str(row["email"]).strip().lower()
            if not ext_id or not full_name or "@" not in email:
                continue
            existing = (
                db.query(Customer)
                .filter(Customer.business_id == business_id, Customer.external_id == ext_id)
                .first()
            )
            if existing:
                existing.full_name = full_name
                existing.email = email
                imported_count += 1
            else:
                db.add(
                    Customer(
                        business_id=business_id,
                        external_id=ext_id,
                        full_name=full_name,
                        email=email,
                        city=str(row.get("city", "")) or None,
                        country=str(row.get("country", "US")) or "US",
                        acquisition_channel=str(row.get("acquisition_channel", "import")) or "import",
                        is_synthetic=is_synthetic,
                    )
                )
                imported_count += 1

    elif target_entity == "competitors":
        prod_sku_map = {
            p.sku.lower(): p.id
            for p in db.query(Product).filter(Product.business_id == business_id).all()
        }
        for _, row in cleaned.iterrows():
            comp_name = str(row["competitor_name"]).strip()
            comp_sku = str(row["competitor_sku"]).strip()
            prod_name = str(row["product_name"]).strip()
            cat_name = str(row["category_name"]).strip()
            comp_price = float(row["competitor_price"])
            if not comp_name or not comp_sku or comp_price <= 0:
                continue
            matched_pid = prod_sku_map.get(str(row.get("matched_sku", "")).strip().lower())
            promo = float(row["promo_price"]) if pd.notna(row.get("promo_price")) else None
            db.add(
                CompetitorProduct(
                    business_id=business_id,
                    product_id=matched_pid,
                    competitor_name=comp_name,
                    competitor_sku=comp_sku,
                    product_name=prod_name,
                    category_name=cat_name,
                    competitor_price=comp_price,
                    promo_price=promo,
                    rating_avg=float(row.get("rating_avg", 4.2) or 4.2),
                    review_count=int(float(row.get("review_count", 25) or 25)),
                    market_tier=str(row.get("market_tier", "mid_market"))[:40],
                    source_name=f"upload:{Path(filename).name}",
                    is_synthetic=is_synthetic,
                )
            )
            imported_count += 1

    prev_versions = (
        db.query(UploadedDataset)
        .filter(
            UploadedDataset.business_id == business_id,
            UploadedDataset.name == filename,
            UploadedDataset.target_entity == target_entity,
        )
        .count()
    )

    safe_name = Path(filename).name
    stored_path = settings.upload_dir / f"biz{business_id}_v{prev_versions + 1}_{safe_name}"
    stored_path.write_bytes(raw_bytes)

    ext = Path(filename).suffix.lstrip(".").lower() or "csv"
    record = UploadedDataset(
        business_id=business_id,
        uploaded_by_id=user_id,
        name=safe_name,
        source_type=ext,
        target_entity=target_entity,
        version=prev_versions + 1,
        file_path=str(stored_path),
        row_count=quality_report["row_count"],
        valid_row_count=imported_count,
        duplicate_count=quality_report["duplicate_count"],
        missing_cell_count=quality_report["missing_cell_count"],
        quality_score=quality_report["quality_score"],
        status="processed",
        is_synthetic=is_synthetic,
        column_mapping_json=json.dumps(column_mapping or {}),
        quality_report_json=json.dumps(quality_report),
    )
    db.add(record)
    db.flush()

    db.add(
        DataProcessingLog(
            business_id=business_id,
            user_id=user_id,
            dataset_id=record.id,
            action="dataset_validated_and_imported",
            status="completed" if quality_report["quality_score"] >= 70.0 else "warning",
            records_processed=imported_count,
            details_json=json.dumps(
                {
                    "filename": safe_name,
                    "target_entity": target_entity,
                    "version": record.version,
                    "duplicates_removed": quality_report["duplicate_count"],
                    "quality_score": quality_report["quality_score"],
                }
            ),
        )
    )

    if quality_report["quality_score"] < 80.0:
        create_notification(
            db,
            business_id=business_id,
            category="data_quality",
            severity="warning",
            title=f"Data Quality Warning: {safe_name}",
            message=f"Quality score is {quality_report['quality_score']}%. Issues: {'; '.join(quality_report['issues'])}",
        )

    doc_store.insert_one(
        "dataset_previews",
        {
            "business_id": business_id,
            "filename": safe_name,
            "target_entity": target_entity,
            "version": prev_versions + 1,
            "quality_report": quality_report,
            "sample_rows": cleaned.head(10).to_dict(orient="records"),
        },
    )
    record_audit_log(
        db,
        action="dataset.imported",
        resource_type="uploaded_dataset",
        user_id=user_id,
        business_id=business_id,
        details={"filename": safe_name, "imported": imported_count, "quality": quality_report["quality_score"]},
    )
    db.commit()
    cache.clear_prefix(f"analytics:{business_id}:")
    db.refresh(record)
    return record


def evaluate_business_data_quality(db: Session, business_id: int) -> dict[str, Any]:
    """Audit live database records for anomalies, missing metadata, or inconsistencies."""
    products = db.query(Product).filter(Product.business_id == business_id).all()
    customers = db.query(Customer).filter(Customer.business_id == business_id).all()

    negative_margin = [p.sku for p in products if p.cost_price > p.unit_price]
    missing_desc = [p.sku for p in products if not p.description]
    zero_order_customers = sum(1 for c in customers if c.total_orders == 0)
    synthetic_products = sum(1 for p in products if p.is_synthetic)
    synthetic_customers = sum(1 for c in customers if c.is_synthetic)

    score = 100.0
    if products:
        score -= (len(negative_margin) / len(products)) * 30.0
        score -= (len(missing_desc) / len(products)) * 10.0
    score = round(max(0.0, score), 2)

    return {
        "overall_quality_score": score,
        "total_products": len(products),
        "total_customers": len(customers),
        "synthetic_records": {
            "products": synthetic_products,
            "customers": synthetic_customers,
            "clearly_labeled": True,
        },
        "anomalies": {
            "negative_margin_skus": negative_margin[:20],
            "products_missing_description": len(missing_desc),
            "customers_with_zero_orders": zero_order_customers,
        },
    }


def export_entity_csv(db: Session, business_id: int, entity: str) -> str:
    """Serialize live products, customers, or orders into a clean RFC-4180 CSV string."""
    normalized = entity.lower().strip()
    buf = StringIO()

    if normalized == "products":
        rows = (
            db.query(Product)
            .options(joinedload(Product.category), joinedload(Product.inventory))
            .filter(Product.business_id == business_id)
            .order_by(Product.id.asc())
            .all()
        )
        fields = ["sku", "name", "category", "unit_price", "cost_price", "stock_on_hand", "is_active", "is_synthetic"]
        writer = csv.DictWriter(buf, fieldnames=fields)
        writer.writeheader()
        for p in rows:
            writer.writerow(
                {
                    "sku": p.sku,
                    "name": p.name,
                    "category": p.category.name if p.category else "",
                    "unit_price": p.unit_price,
                    "cost_price": p.cost_price,
                    "stock_on_hand": p.inventory.quantity_on_hand if p.inventory else 0,
                    "is_active": p.is_active,
                    "is_synthetic": p.is_synthetic,
                }
            )
        return buf.getvalue()

    if normalized == "customers":
        rows = (
            db.query(Customer)
            .filter(Customer.business_id == business_id)
            .order_by(Customer.id.asc())
            .all()
        )
        fields = [
            "external_id",
            "full_name",
            "email",
            "country",
            "city",
            "segment_label",
            "lifetime_value",
            "total_orders",
            "is_synthetic",
        ]
        writer = csv.DictWriter(buf, fieldnames=fields)
        writer.writeheader()
        for c in rows:
            writer.writerow(
                {
                    "external_id": c.external_id,
                    "full_name": c.full_name,
                    "email": c.email,
                    "country": c.country,
                    "city": c.city or "",
                    "segment_label": c.segment_label or "",
                    "lifetime_value": c.lifetime_value,
                    "total_orders": c.total_orders,
                    "is_synthetic": c.is_synthetic,
                }
            )
        return buf.getvalue()

    if normalized == "orders":
        rows = (
            db.query(Order)
            .filter(Order.business_id == business_id)
            .order_by(Order.ordered_at.desc())
            .all()
        )
        fields = ["order_number", "customer_id", "status", "channel", "total_amount", "discount_amount", "ordered_at"]
        writer = csv.DictWriter(buf, fieldnames=fields)
        writer.writeheader()
        for o in rows:
            writer.writerow(
                {
                    "order_number": o.order_number,
                    "customer_id": o.customer_id,
                    "status": o.status,
                    "channel": o.channel,
                    "total_amount": o.total_amount,
                    "discount_amount": o.discount_amount,
                    "ordered_at": o.ordered_at.isoformat() if o.ordered_at else "",
                }
            )
        return buf.getvalue()

    raise ValidationFailureError("Unsupported export entity. Choose 'products', 'customers', or 'orders'.")

