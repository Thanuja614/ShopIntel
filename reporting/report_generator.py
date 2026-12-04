"""Automated downloadable CSV, Excel, and PDF business intelligence report generator."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from analytics.business_analytics import get_business_dashboard, get_inventory_analytics, get_product_performance
from analytics.customer_intelligence import analyze_customers
from backend.core.config import get_settings
from backend.db.models.intelligence import ReportRecord
from forecasting.sales_forecaster import run_sales_forecast


def _collect_report_dataset(db: Session, business_id: int, report_type: str) -> tuple[str, List[Dict[str, Any]], Dict[str, Any]]:
    """Gather structured tabular rows and summary KPIs for a requested report type."""
    if report_type == "customer_behavior":
        data = analyze_customers(db, business_id)
        return "Customer Behavior & RFM Report", data["customers"][:100], data["summary"]
    if report_type == "product_performance":
        data = get_product_performance(db, business_id)
        return "Product Performance & Profitability Report", data["products"], {"categories": len(data["category_performance"])}
    if report_type == "inventory_planning":
        data = get_inventory_analytics(db, business_id)
        return "Inventory & Restock Planning Report", data["items"], data["summary"]
    if report_type == "sales_forecast":
        data = run_sales_forecast(db, business_id, horizon_days=30, persist=False)
        return "ML Sales Forecast Report", data["daily_forecast"], data.get("metrics", {})

    # Default: executive revenue summary
    dash = get_business_dashboard(db, business_id)
    return "Executive Revenue & KPI Summary", dash["monthly_sales"], dash["kpis"]


def generate_report_file(
    db: Session,
    business_id: int,
    user_id: int | None,
    report_type: str,
    export_format: str,
) -> ReportRecord:
    """Build a downloadable CSV, XLSX, or PDF report and persist its metadata."""
    settings = get_settings()
    fmt = export_format.lower().strip()
    if fmt not in {"csv", "xlsx", "pdf"}:
        fmt = "csv"

    title, rows, summary = _collect_report_dataset(db, business_id, report_type)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"shopintel_{report_type}_{stamp}.{fmt}"
    out_path: Path = settings.export_dir / filename

    df = pd.DataFrame(rows) if rows else pd.DataFrame([summary])

    if fmt == "csv":
        df.to_csv(out_path, index=False)
    elif fmt == "xlsx":
        with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
            pd.DataFrame([summary]).to_excel(writer, sheet_name="Summary", index=False)
            df.to_excel(writer, sheet_name="Details", index=False)
    elif fmt == "pdf":
        doc = SimpleDocTemplate(str(out_path), pagesize=letter)
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(f"ShopIntel BI — {title}", styles["Title"]),
            Paragraph(f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]),
            Spacer(1, 12),
            Paragraph("Executive Summary Metrics", styles["Heading2"]),
        ]
        summary_rows = [["Metric", "Value"]] + [[str(k), str(v)] for k, v in summary.items()]
        summary_table = Table(summary_rows, colWidths=[220, 260])
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                ]
            )
        )
        elements.append(summary_table)
        elements.append(Spacer(1, 16))
        elements.append(Paragraph("Detailed Records (Top 25 Rows)", styles["Heading2"]))

        preview = df.head(25)
        cols = list(preview.columns)[:6]
        table_data = [cols] + [[str(val)[:28] for val in row] for row in preview[cols].to_numpy()]
        detail_table = Table(table_data)
        detail_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                ]
            )
        )
        elements.append(detail_table)
        doc.build(elements)

    record = ReportRecord(
        business_id=business_id,
        created_by_id=user_id,
        title=title,
        report_type=report_type,
        export_format=fmt,
        file_path=str(out_path),
        parameters_json=json.dumps({"rows": len(rows)}),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record

