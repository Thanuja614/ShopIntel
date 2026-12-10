"""Tests for dataset upload column mapping, deduplication, quality alerts, and rejection rules."""

import json

from fastapi.testclient import TestClient


def test_json_dataset_upload_column_mapping_and_dedup(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    records = [
        {"ItemCode": "MAP-SKU-01", "ItemTitle": "Mapped Sensor Hub", "PriceUSD": 79.5},
        {"ItemCode": "MAP-SKU-01", "ItemTitle": "Mapped Sensor Hub", "PriceUSD": 79.5},
        {"ItemCode": "MAP-SKU-02", "ItemTitle": "Mapped Dock Pro", "PriceUSD": 119.0},
    ]
    payload = json.dumps({"records": records}).encode("utf-8")
    mapping = json.dumps({"ItemCode": "sku", "ItemTitle": "name", "PriceUSD": "unit_price"})

    resp = client.post(
        "/api/v1/datasets/upload",
        headers=analyst_headers,
        files={"file": ("mapped_products.json", payload, "application/json")},
        data={
            "target_entity": "products",
            "column_mapping_json": mapping,
            "missing_strategy": "drop_required",
            "is_synthetic": "true",
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["row_count"] == 3
    assert body["quality_report"]["duplicate_count"] == 1
    assert body["valid_row_count"] == 2
    assert body["is_synthetic"] is True


def test_dataset_upload_rejections(client: TestClient, analyst_headers: dict[str, str]) -> None:
    bad_ext = client.post(
        "/api/v1/datasets/upload",
        headers=analyst_headers,
        files={"file": ("notes.txt", b"hello world", "text/plain")},
        data={"target_entity": "products"},
    )
    assert bad_ext.status_code == 422

    bad_entity = client.post(
        "/api/v1/datasets/upload",
        headers=analyst_headers,
        files={"file": ("data.csv", b"a,b\n1,2\n", "text/csv")},
        data={"target_entity": "invoices"},
    )
    assert bad_entity.status_code == 422

    missing_cols = client.post(
        "/api/v1/datasets/upload",
        headers=analyst_headers,
        files={"file": ("missing.csv", b"sku,title\nA1,Test\n", "text/csv")},
        data={"target_entity": "products"},
    )
    assert missing_cols.status_code == 422
