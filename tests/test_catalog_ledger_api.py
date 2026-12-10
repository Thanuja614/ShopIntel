"""Tests for product archiving, SKU price history tracking, and inventory movement ledger."""

from tests.conftest import ASGITestClient


def test_price_history_archive_and_inventory_movements(
    client: ASGITestClient,
    admin_headers: dict[str, str],
) -> None:
    cats = client.get("/api/v1/catalog/categories", headers=admin_headers).json()
    cat_id = cats[0]["id"]

    created = client.post(
        "/api/v1/catalog/products",
        headers=admin_headers,
        json={
            "sku": "LEDGER-SKU-01",
            "name": "Ledger Test Lamp",
            "category_id": cat_id,
            "unit_price": 80.0,
            "cost_price": 30.0,
            "initial_stock": 25,
        },
    )
    assert created.status_code == 201
    pid = created.json()["id"]

    # Update price -> records ProductPriceHistory
    upd = client.patch(
        f"/api/v1/catalog/products/{pid}",
        headers=admin_headers,
        json={"unit_price": 92.0},
    )
    assert upd.status_code == 200

    hist = client.get(f"/api/v1/catalog/products/{pid}/price-history", headers=admin_headers)
    assert hist.status_code == 200
    assert len(hist.json()) == 1
    assert hist.json()[0]["old_price"] == 80.0
    assert hist.json()[0]["new_price"] == 92.0

    # Inventory movement ledger
    moves = client.get(f"/api/v1/catalog/inventory/movements?product_id={pid}", headers=admin_headers)
    assert moves.status_code == 200
    assert len(moves.json()) >= 1
    assert moves.json()[0]["change_qty"] == 25

    # Soft-archive SKU
    arch = client.delete(f"/api/v1/catalog/products/{pid}", headers=admin_headers)
    assert arch.status_code == 200
    check = client.get("/api/v1/catalog/products?search=LEDGER-SKU-01", headers=admin_headers).json()["items"][0]
    assert check["is_active"] is False
