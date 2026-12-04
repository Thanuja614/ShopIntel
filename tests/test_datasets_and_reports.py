"""Dataset ingestion, data quality monitoring, and CSV/Excel/PDF reporting tests."""

from fastapi.testclient import TestClient


def test_csv_dataset_upload_and_quality_monitoring(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    csv_payload = (
        "sku,name,unit_price,cost_price,category,stock\n"
        "IMP-1001,Imported Smart Mug,49.99,18.0,Home & Living,60\n"
        "IMP-1002,Imported Desk Mat,34.50,11.0,Office & Stationery,45\n"
        "IMP-1002,Imported Desk Mat,34.50,11.0,Office & Stationery,45\n"
    ).encode("utf-8")

    upload = client.post(
        "/api/v1/datasets/upload",
        headers=analyst_headers,
        data={"target_entity": "products", "is_synthetic": "true"},
        files={"file": ("products_import.csv", csv_payload, "text/csv")},
    )
    assert upload.status_code == 201, upload.text
    body = upload.json()
    assert body["row_count"] == 3
    assert body["valid_row_count"] == 2
    assert body["quality_report"]["duplicate_count"] == 1

    quality = client.get("/api/v1/datasets/quality", headers=analyst_headers)
    assert quality.status_code == 200
    assert quality.json()["synthetic_records"]["clearly_labeled"] is True


def test_generate_and_download_csv_xlsx_pdf_reports(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    for fmt in ("csv", "xlsx", "pdf"):
        gen = client.post(
            "/api/v1/reports/generate",
            headers=analyst_headers,
            json={"report_type": "executive_summary", "export_format": fmt},
        )
        assert gen.status_code == 201, gen.text
        dl_url = gen.json()["download_url"]
        dl = client.get(dl_url, headers=analyst_headers)
        assert dl.status_code == 200
        assert len(dl.content) > 50

