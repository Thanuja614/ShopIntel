"""Tests validating CSV, multi-sheet XLSX, and PDF BI report generation and download."""

from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import load_workbook


def test_all_report_types_and_xlsx_pdf_csv_formats(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    report_cases = [
        ("executive_summary", "xlsx"),
        ("customer_behavior", "pdf"),
        ("product_performance", "csv"),
        ("inventory_planning", "csv"),
        ("sales_forecast", "csv"),
        ("competitor_intelligence", "csv"),
        ("returns_refunds", "csv"),
        ("supplier_performance", "csv"),
        ("pricing_analytics", "csv"),
    ]

    for r_type, fmt in report_cases:
        created = client.post(
            "/api/v1/reports/generate",
            headers=analyst_headers,
            json={"report_type": r_type, "export_format": fmt},
        )
        assert created.status_code == 201, created.text
        meta = created.json()
        assert meta["report_type"] == r_type
        assert meta["export_format"] == fmt

        dl = client.get(meta["download_url"], headers=analyst_headers)
        assert dl.status_code == 200
        if fmt == "xlsx":
            wb = load_workbook(BytesIO(dl.content))
            assert "Summary" in wb.sheetnames
            assert "Details" in wb.sheetnames
        elif fmt == "pdf":
            assert dl.content.startswith(b"%PDF-")
        else:
            lines = dl.text.splitlines()
            assert len(lines) >= 2

    missing = client.get("/api/v1/reports/999999/download", headers=analyst_headers)
    assert missing.status_code == 404
