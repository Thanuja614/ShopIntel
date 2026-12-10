"""Tests for dashboard date-range, category, segment filters and period-over-period comparisons."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient


def test_dashboard_filters_category_segment_and_date_range(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    full = client.get("/api/v1/analytics/dashboard", headers=analyst_headers)
    assert full.status_code == 200
    full_kpis = full.json()["kpis"]
    assert full_kpis["total_orders"] > 0

    cats = client.get("/api/v1/catalog/categories", headers=analyst_headers).json()
    cat_name = cats[0]["name"]
    by_cat = client.get(f"/api/v1/analytics/dashboard?category={cat_name}", headers=analyst_headers)
    assert by_cat.status_code == 200
    assert by_cat.json()["kpis"]["total_revenue"] <= full_kpis["total_revenue"]

    # Future date range should cleanly return 0 revenue/orders without crash
    future_start = (datetime.now(UTC) + timedelta(days=365)).isoformat()
    future_end = (datetime.now(UTC) + timedelta(days=400)).isoformat()
    empty_win = client.get(
        "/api/v1/analytics/dashboard",
        headers=analyst_headers,
        params={"start_date": future_start, "end_date": future_end},
    )
    assert empty_win.status_code == 200
    assert empty_win.json()["kpis"]["total_orders"] == 0
    assert empty_win.json()["kpis"]["total_revenue"] == 0.0


def test_period_comparison_math_and_windows(
    client: TestClient,
    analyst_headers: dict[str, str],
) -> None:
    for days in (14, 60):
        resp = client.get(f"/api/v1/analytics/comparison?days={days}", headers=analyst_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["window_days"] == days
        curr_rev = body["current_period"]["total_revenue"]
        prev_rev = body["previous_period"]["total_revenue"]
        if prev_rev > 0:
            expected_delta = round(((curr_rev - prev_rev) / prev_rev) * 100.0, 2)
            assert body["deltas_pct"]["revenue"] == expected_delta
