"""Tests for the ShopIntel operational CLI (`scripts/shopintel_cli.py`)."""

from pathlib import Path

from backend.db.session import SessionLocal
from scripts.shopintel_cli import run_cli


def test_cli_seed_health_and_audit_quality(client):
    with SessionLocal() as db:
        seeded = run_cli(["seed"], db=db)
        assert seeded["status"] == "seeded"
        assert seeded["products"] > 0

        health = run_cli(["--business-id", str(seeded["business_id"]), "health"], db=db)
        assert health["status"] == "healthy"
        assert health["database_connected"] is True
        assert health["counts"]["products"] == seeded["products"]

        quality = run_cli(["--business-id", str(seeded["business_id"]), "audit-quality"], db=db)
        assert "overall_quality_score" in quality
        assert quality["total_products"] == health["counts"]["products"]


def test_cli_run_alerts_and_export_report(client):
    with SessionLocal() as db:
        alert_res = run_cli(
            ["--business-id", "1", "run-alerts", "--low-stock-threshold", "1"],
            db=db,
        )
        assert "snapshot_id" in alert_res
        assert alert_res["alerts"]["rules_evaluated"] == 4

        export_res = run_cli(
            [
                "--business-id",
                "1",
                "export-report",
                "--type",
                "executive_summary",
                "--format",
                "csv",
            ],
            db=db,
        )
        assert export_res["export_format"] == "csv"
        assert Path(export_res["file_path"]).exists()


def test_cli_loc_report():
    loc = run_cli(["loc-report"])
    assert loc["total_verified_loc"] > 0
    assert loc["backend"] > 0
    assert loc["frontend"] > 0
