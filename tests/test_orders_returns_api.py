"""Tests for order detail, status workflow, line-item return restock, and payment ledger APIs."""

from tests.conftest import ASGITestClient


def test_order_detail_status_return_and_payments(
    client: ASGITestClient,
    admin_headers: dict[str, str],
) -> None:
    prods = client.get("/api/v1/catalog/products?page_size=5", headers=admin_headers).json()["items"]
    prod = prods[0]
    cust = client.get("/api/v1/commerce/customers?page_size=5", headers=admin_headers).json()["items"][0]
    stock_before = prod["quantity_on_hand"]

    created = client.post(
        "/api/v1/commerce/orders",
        headers=admin_headers,
        json={"customer_id": cust["id"], "items": [{"product_id": prod["id"], "quantity": 2}], "channel": "web"},
    )
    assert created.status_code == 201, created.text
    order = created.json()
    order_id = order["id"]
    item_id = order["items"][0]["id"]

    # Detail
    detail = client.get(f"/api/v1/commerce/orders/{order_id}", headers=admin_headers)
    assert detail.status_code == 200
    assert detail.json()["order_number"] == order["order_number"]

    # Status update
    patched = client.patch(
        f"/api/v1/commerce/orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "shipped"},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "shipped"

    # Line-item return with restock
    ret = client.post(
        f"/api/v1/commerce/orders/{order_id}/return",
        headers=admin_headers,
        json={"order_item_id": item_id, "reason": "Defective / Damaged", "restock": True},
    )
    assert ret.status_code == 200, ret.text
    assert ret.json()["status"] == "refunded"
    assert ret.json()["items"][0]["is_returned"] is True

    # Stock restored
    after = client.get(f"/api/v1/catalog/products?search={prod['sku']}", headers=admin_headers).json()["items"][0]
    assert after["quantity_on_hand"] == stock_before

    # Payment ledger
    payments = client.get("/api/v1/commerce/payments?limit=20", headers=admin_headers)
    assert payments.status_code == 200
    assert any(p["order_id"] == order_id for p in payments.json())
