"""Authentication, session management, password reset, and RBAC tests."""

from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_register_login_refresh_and_reset_flow(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.owner@example.com",
            "password": "StrongPassword99!",
            "full_name": "Jordan Blake",
            "role": "business_owner",
            "business_name": "Blake Digital Goods",
        },
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    assert data["user"]["role"] == "business_owner"
    headers = {"Authorization": f"Bearer {data['access_token']}"}

    # Profile update
    me = client.patch("/api/v1/auth/me", headers=headers, json={"job_title": "Founder"})
    assert me.status_code == 200
    assert me.json()["job_title"] == "Founder"

    # Refresh token rotation
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": data["refresh_token"]})
    assert ref.status_code == 200
    new_token = ref.json()["access_token"]

    # Sessions & login history
    sess = client.get("/api/v1/auth/sessions", headers={"Authorization": f"Bearer {new_token}"})
    assert sess.status_code == 200
    assert len(sess.json()) >= 1

    hist = client.get("/api/v1/auth/login-history", headers={"Authorization": f"Bearer {new_token}"})
    assert hist.status_code == 200
    assert len(hist.json()) >= 1

    # Forgot + Reset password
    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "new.owner@example.com"})
    assert forgot.status_code == 200
    detail = forgot.json()["detail"]
    reset_token = detail.split("reset_token=")[1]

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "UpdatedPassword88!"},
    )
    assert reset.status_code == 200

    relogin = client.post(
        "/api/v1/auth/login",
        json={"email": "new.owner@example.com", "password": "UpdatedPassword88!"},
    )
    assert relogin.status_code == 200


def test_rbac_blocks_analyst_from_admin_endpoints(
    client: TestClient,
    analyst_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    forbidden = client.get("/api/v1/admin/users", headers=analyst_headers)
    assert forbidden.status_code == 403

    allowed = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert allowed.status_code == 200
    assert allowed.json()["system_health"]["database_connected"] is True

