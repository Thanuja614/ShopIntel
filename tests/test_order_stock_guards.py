"""Tests for inventory stock guards, discount/tax calculation, and duplicate return protection."""

from fastapi.testclient import TestClient


def test_order_insufficient_stock_and_duplicate_return_guard(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    cats = client.get("/api/v1/catalog/categories", headers=admin_headers).json()
    cat_id = cats[0]["id"]
    sku = client.post(
        "/api/v1/catalog/products",
        headers=admin_headers,
        json={
            "sku": "GUARD-SKU-01",
            "name": "Stock Guard Widget",
            "category_id": cat_id,
            "unit_price": 50.0,
            "cost_price": 20.0,
            "initial_stock": 5,
            "reorder_point": 2,
        },
    )
    assert sku.status_code == 201
    pid = sku.json()["id"]

    customers = client.get("/api/v1/commerce/customers?page_size=2", headers=admin_headers).json()["items"]
    cid = customers[0]["id"]

    # Exceeding available stock of 5 units raises 422
    too_much = client.post(
        "/api/v1/commerce/orders",
        headers=admin_headers,
        json={
            "customer_id": cid,
            "items": [{"product_id": pid, "quantity": 6, "discount_amount": 0.0}],
        },
    )
    assert too_much.status_code == 422

    # Valid order with 2 units ($100 gross, $10 discount -> $90 taxable, 10% tax = $9, shipping $5 => $104)
    ok = client.post(
        "/api/v1/commerce/orders",
        headers=admin_headers,
        json={
            "customer_id": cid,
            "items": [{"product_id": pid, "quantity": 2, "discount_amount": 10.0}],
            "shipping_amount": 5.0,
            "tax_rate": 0.1,
        },
    )
    assert ok.status_code == 201, ok.text
    order = ok.json()
    assert order["subtotal_amount"] == 100.0
    assert order["discount_amount"] == 10.0
    assert order["tax_amount"] == 9.0
    assert order["total_amount"] == 104.0
    item_id = order["items"][0]["id"]

    # First return succeeds & triggers full refund status since it's the only line item
    ret1 = client.post(
        f"/api/v1/commerce/orders/{order['id']}/return",
        headers=admin_headers,
        json={"order_item_id": item_id, "reason": "Defective seal", "restock": True},
    )
    assert ret1.status_code == 200
    assert ret1.json()["status"] == "refunded"

    # Duplicate return of the same line item yields 409 Conflict
    ret2 = client.post(
        f"/api/v1/commerce/orders/{order['id']}/return",
        headers=admin_headers,
        json={"order_item_id": item_id, "reason": "Duplicate submit", "restock": True},
    )
    assert ret2.status_code == 409
