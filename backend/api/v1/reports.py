"""Business intelligence report generation and download endpoints."""

from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.api.deps import get_current_user, require_roles
from backend.core.exceptions import NotFoundError
from backend.db.models.auth import User
from backend.db.models.intelligence import ReportRecord
from backend.db.session import get_db
from reporting.report_generator import generate_report_file

router = APIRouter(prefix="/reports", tags=["BI Reporting & Exports"])


class ReportRequest(BaseModel):
    """Generate a downloadable BI report."""

    report_type: str = Field(
        default="executive_summary",
        pattern="^(executive_summary|customer_behavior|product_performance|inventory_planning|sales_forecast|competitor_intelligence|returns_refunds|supplier_performance|pricing_analytics)$",
    )
    export_format: str = Field(default="pdf", pattern="^(csv|xlsx|pdf)$")


@router.get("/")
def list_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    """List previously generated reports."""
    rows = (
        db.query(ReportRecord)
        .filter(ReportRecord.business_id == (current_user.business_id or 1))
        .order_by(ReportRecord.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": r.id,
            "title": r.title,
            "report_type": r.report_type,
            "export_format": r.export_format,
            "created_at": r.created_at,
            "download_url": f"/api/v1/reports/{r.id}/download",
        }
        for r in rows
    ]


@router.post("/generate", status_code=201)
def create_report(
    payload: ReportRequest,
    current_user: User = Depends(require_roles("admin", "business_owner", "analyst")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Generate a new CSV, XLSX, or PDF report."""
    record = generate_report_file(
        db=db,
        business_id=current_user.business_id or 1,
        user_id=current_user.id,
        report_type=payload.report_type,
        export_format=payload.export_format,
    )
    return {
        "id": record.id,
        "title": record.title,
        "report_type": record.report_type,
        "export_format": record.export_format,
        "created_at": record.created_at,
        "download_url": f"/api/v1/reports/{record.id}/download",
    }


@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FileResponse:
    """Download a generated report file."""
    record = (
        db.query(ReportRecord)
        .filter(
            ReportRecord.id == report_id,
            ReportRecord.business_id == (current_user.business_id or 1),
        )
        .first()
    )
    if not record or not Path(record.file_path).exists():
        raise NotFoundError("Report file not found.")

    media_types = {
        "csv": "text/csv",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "pdf": "application/pdf",
    }
    return FileResponse(
        path=record.file_path,
        filename=Path(record.file_path).name,
        media_type=media_types.get(record.export_format, "application/octet-stream"),
    )

