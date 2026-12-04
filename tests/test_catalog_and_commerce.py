"""Catalog, inventory, customer, order, and campaign integration tests."""

from fastapi.testclient import TestClient


def test_catalog_order_and_inventory_deduction(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    cat = client.post(
        "/api/v1/catalog/categories",
        headers=admin_headers,
        json={"name": "Smart Wearables", "description": "Test category"},
    )
    assert cat.status_code == 201, cat.text
    cat_id = cat.json()["id"]

    prod = client.post(
        "/api/v1/catalog/products",
        headers=admin_headers,
        json={
            "sku": "TST-WATCH-01",
            "name": "PulseWatch Pro",
            "category_id": cat_id,
            "unit_price": 199.0,
            "cost_price": 80.0,
            "initial_stock": 20,
            "reorder_point": 5,
        },
    )
    assert prod.status_code == 201, prod.text
    product_id = prod.json()["id"]

    cust = client.post(
        "/api/v1/commerce/customers",
        headers=admin_headers,
        json={
            "external_id": "CUST-TEST-01",
            "full_name": "Alex Rivera",
            "email": "alex.rivera@example.com",
            "acquisition_channel": "organic",
        },
    )
    assert cust.status_code == 201, cust.text
    customer_id = cust.json()["id"]

    order = client.post(
        "/api/v1/commerce/orders",
        headers=admin_headers,
        json={
            "customer_id": customer_id,
            "items": [{"product_id": product_id, "quantity": 3}],
            "channel": "web",
        },
    )
    assert order.status_code == 201, order.text
    assert order.json()["total_amount"] > 500

    # Verify inventory deducted from 20 -> 17
    prods = client.get("/api/v1/catalog/products?search=TST-WATCH-01", headers=admin_headers)
    assert prods.status_code == 200
    assert prods.json()["items"][0]["quantity_on_hand"] == 17


def test_cart_event_tracking(client: TestClient, admin_headers: dict[str, str]) -> None:
    resp = client.post(
        "/api/v1/commerce/cart-events",
        headers=admin_headers,
        json={
            "session_token": "test-cart-session-99",
            "event_type": "add_to_cart",
            "quantity": 2,
        },
    )
    assert resp.status_code == 201
    assert "cart_id=" in resp.json()["detail"]

