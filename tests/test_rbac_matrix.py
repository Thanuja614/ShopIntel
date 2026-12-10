"""Comprehensive Role-Based Access Control matrix tests across all 4 ShopIntel roles."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_rbac_matrix_across_four_roles(client: TestClient) -> None:
    # Unauthenticated access rejected
    assert client.get("/api/v1/analytics/dashboard").status_code == 401

    admin = _login(client, "admin@shopintel.io", "Admin123!")
    owner = _login(client, "owner@shopintel.io", "Owner123!")
    analyst = _login(client, "analyst@shopintel.io", "Analyst123!")
    staff = _login(client, "staff@shopintel.io", "Staff123!")

    # 1. Admin & Owner overview routes
    assert client.get("/api/v1/admin/overview", headers=admin).status_code == 200
    assert client.get("/api/v1/admin/overview", headers=owner).status_code == 200
    assert client.get("/api/v1/admin/overview", headers=analyst).status_code == 403
    assert client.get("/api/v1/admin/overview", headers=staff).status_code == 403

    # 2. Strict admin-only business creation (owners can read their own business, not create new tenants)
    assert client.get("/api/v1/admin/businesses", headers=admin).status_code == 200
    assert client.get("/api/v1/admin/businesses", headers=owner).status_code == 200
    assert (
        client.post(
            "/api/v1/admin/businesses",
            headers=owner,
            json={"name": "Unauthorized Tenant", "industry": "Retail"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/admin/businesses",
            headers=admin,
            json={"name": "RBAC Admin Tenant", "industry": "E-Commerce"},
        ).status_code
        == 201
    )

    # 3. Analyst vs Staff permissions on campaigns & automation vs catalog writes
    now = datetime.now(UTC)
    camp_payload = {
        "name": "RBAC Guard Test",
        "channel": "Email",
        "budget": 1000.0,
        "start_date": now.isoformat(),
        "end_date": (now + timedelta(days=7)).isoformat(),
    }
    assert client.post("/api/v1/commerce/campaigns", headers=staff, json=camp_payload).status_code == 403
    assert client.post("/api/v1/commerce/campaigns", headers=analyst, json=camp_payload).status_code == 201

    assert client.post("/api/v1/automation/run", headers=staff, json={"thresholds": {}}).status_code == 403
    assert client.post("/api/v1/automation/run", headers=analyst, json={"thresholds": {}}).status_code == 201

    cats = client.get("/api/v1/catalog/categories", headers=staff).json()
    cat_id = cats[0]["id"]
    sku_payload = {
        "sku": "SKU-RBAC-CHECK",
        "name": "RBAC Product Check",
        "category_id": cat_id,
        "unit_price": 25.0,
        "cost_price": 10.0,
    }
    assert client.post("/api/v1/catalog/products", headers=analyst, json=sku_payload).status_code == 403
    created_sku = client.post("/api/v1/catalog/products", headers=staff, json=sku_payload)
    assert created_sku.status_code == 201
    sku_id = created_sku.json()["id"]

    # Staff cannot delete/archive SKUs; Owner/Admin can
    assert client.delete(f"/api/v1/catalog/products/{sku_id}", headers=staff).status_code == 403
    assert client.delete(f"/api/v1/catalog/products/{sku_id}", headers=owner).status_code == 200
