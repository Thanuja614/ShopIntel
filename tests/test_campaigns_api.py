"""Tests for marketing campaign PATCH lifecycle endpoint."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient


def test_update_campaign_status_and_budget(client: TestClient, analyst_headers: dict[str, str]) -> None:
    now = datetime.now(UTC)
    created = client.post(
        "/api/v1/commerce/campaigns",
        headers=analyst_headers,
        json={
            "name": "Winter Retention Push",
            "channel": "Email",
            "budget": 3500.0,
            "spend": 900.0,
            "discount_percent": 15.0,
            "start_date": now.isoformat(),
            "end_date": (now + timedelta(days=14)).isoformat(),
            "status": "active",
        },
    )
    assert created.status_code == 201
    camp_id = created.json()["id"]

    updated = client.patch(
        f"/api/v1/commerce/campaigns/{camp_id}",
        headers=analyst_headers,
        json={"status": "paused", "budget": 4200.0, "conversions": 28, "attributed_revenue": 5400.0},
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["status"] == "paused"
    assert body["budget"] == 4200.0
    assert body["conversions"] == 28

    invalid = client.patch(
        f"/api/v1/commerce/campaigns/{camp_id}",
        headers=analyst_headers,
        json={"status": "unknown_state"},
    )
    assert invalid.status_code == 422
