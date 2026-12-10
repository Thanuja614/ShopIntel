"""Tests for admin audit log filters and summary aggregation endpoint."""

from fastapi.testclient import TestClient


def test_admin_audit_filters_and_summary(client: TestClient, admin_headers: dict[str, str]) -> None:
    # Trigger a deterministic auditable action
    client.post(
        "/api/v1/admin/cache/clear",
        headers=admin_headers,
    )

    summary = client.get("/api/v1/admin/audit-logs/summary", headers=admin_headers)
    assert summary.status_code == 200
    s_body = summary.json()
    assert "total_events" in s_body
    assert isinstance(s_body["by_action"], list)
    assert isinstance(s_body["by_resource_type"], list)

    filtered = client.get(
        "/api/v1/admin/audit-logs?limit=25",
        headers=admin_headers,
    )
    assert filtered.status_code == 200
    assert isinstance(filtered.json(), list)

    none_match = client.get(
        "/api/v1/admin/audit-logs?resource_type=nonexistent_resource_tag",
        headers=admin_headers,
    )
    assert none_match.status_code == 200
    assert none_match.json() == []
