"""Unit and API tests for monthly acquisition cohort retention matrix."""

from tests.conftest import ASGITestClient


def test_cohort_retention_matrix_endpoint(
    client: ASGITestClient,
    analyst_headers: dict[str, str],
) -> None:
    resp = client.get("/api/v1/analytics/cohorts?max_months=6", headers=analyst_headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["summary"]["total_cohorts"] >= 1
    assert len(data["average_retention_curve"]) >= 1
    assert data["average_retention_curve"][0]["avg_retention_pct"] == 100.0
    assert len(data["cohorts"][0]["periods"]) >= 1
