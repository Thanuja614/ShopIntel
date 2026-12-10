"""Tests for automation threshold alert rules and analytics snapshot runner."""

from tests.conftest import ASGITestClient


def test_automation_rules_and_snapshot_cycle(
    client: ASGITestClient,
    analyst_headers: dict[str, str],
) -> None:
    rules = client.get("/api/v1/automation/rules", headers=analyst_headers)
    assert rules.status_code == 200, rules.text
    assert rules.json()["live_status"]["rules_evaluated"] == 4

    run_res = client.post(
        "/api/v1/automation/run",
        headers=analyst_headers,
        json={"thresholds": {"low_stock_skus": 1.0}},
    )
    assert run_res.status_code == 201, run_res.text
    assert run_res.json()["snapshot_id"] >= 1
    assert run_res.json()["alerts"]["triggered_count"] >= 1

    snaps = client.get("/api/v1/automation/snapshots", headers=analyst_headers)
    assert snaps.status_code == 200
    assert len(snaps.json()) >= 1
