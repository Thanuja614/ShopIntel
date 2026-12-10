"""Dataset upload, import history, versioning, and data quality endpoints."""

import json
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, require_roles
from backend.db.models.auth import User
from backend.db.models.intelligence import DataProcessingLog, UploadedDataset
from backend.db.session import get_db
from backend.schemas.common import MessageResponse
from backend.services.dataset_service import (
    evaluate_business_data_quality,
    export_entity_csv,
    ingest_dataset_file,
)
from database.seed import seed_synthetic_dataset

router = APIRouter(prefix="/datasets", tags=["Dataset Management & Quality"])


@router.get("/")
def list_datasets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """List dataset upload and version history."""
    rows = (
        db.query(UploadedDataset)
        .filter(UploadedDataset.business_id == (current_user.business_id or 1))
        .order_by(UploadedDataset.created_at.desc())
        .all()
    )
    return [
        {
            "id": d.id,
            "name": d.name,
            "source_type": d.source_type,
            "target_entity": d.target_entity,
            "version": d.version,
            "row_count": d.row_count,
            "valid_row_count": d.valid_row_count,
            "duplicate_count": d.duplicate_count,
            "missing_cell_count": d.missing_cell_count,
            "quality_score": d.quality_score,
            "status": d.status,
            "is_synthetic": d.is_synthetic,
            "quality_report": json.loads(d.quality_report_json) if d.quality_report_json else {},
            "created_at": d.created_at,
        }
        for d in rows
    ]


@router.post("/upload", status_code=201)
async def upload_dataset(
    file: UploadFile = File(...),
    target_entity: str = Form(...),
    column_mapping_json: str | None = Form(default=None),
    missing_strategy: str = Form(default="drop_required"),
    is_synthetic: bool = Form(default=False),
    current_user: User = Depends(require_roles("admin", "business_owner", "analyst")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Upload and ingest a CSV, Excel, or JSON dataset with validation and quality scoring."""
    raw = await file.read()
    mapping = json.loads(column_mapping_json) if column_mapping_json else None
    record = ingest_dataset_file(
        db=db,
        business_id=current_user.business_id or 1,
        user_id=current_user.id,
        filename=file.filename or "dataset.csv",
        raw_bytes=raw,
        target_entity=target_entity,
        column_mapping=mapping,
        missing_strategy=missing_strategy,
        is_synthetic=is_synthetic,
    )
    return {
        "id": record.id,
        "name": record.name,
        "version": record.version,
        "row_count": record.row_count,
        "valid_row_count": record.valid_row_count,
        "quality_score": record.quality_score,
        "is_synthetic": record.is_synthetic,
        "quality_report": json.loads(record.quality_report_json) if record.quality_report_json else {},
    }


@router.get("/quality")
def get_data_quality(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Run live data quality monitoring across catalog and customer records."""
    return evaluate_business_data_quality(db, current_user.business_id or 1)


@router.get("/logs")
def get_processing_logs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """List data validation, import, and processing activity logs."""
    rows = (
        db.query(DataProcessingLog)
        .filter(DataProcessingLog.business_id == (current_user.business_id or 1))
        .order_by(DataProcessingLog.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": log.id,
            "dataset_id": log.dataset_id,
            "action": log.action,
            "status": log.status,
            "records_processed": log.records_processed,
            "details": json.loads(log.details_json) if log.details_json else {},
            "created_at": log.created_at,
        }
        for log in rows
    ]


@router.post("/seed-synthetic", response_model=MessageResponse)
def load_synthetic_sample_dataset(
    current_user: User = Depends(require_roles("admin", "business_owner", "analyst")),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Populate clearly labeled synthetic benchmark e-commerce data for analytics and ML testing."""
    summary = seed_synthetic_dataset(db, business_id=current_user.business_id or 1)
    return MessageResponse(
        message="Synthetic benchmark dataset initialized (clearly labeled is_synthetic=true).",
        detail=json.dumps(summary),
    )


@router.get("/export/{entity}")
def export_dataset_entity(
    entity: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download products, customers, or orders dataset as CSV."""
    csv_body = export_entity_csv(db, current_user.business_id or 1, entity)
    filename = f"shopintel_{entity.lower().strip()}.csv"
    return Response(
        content=csv_body,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

