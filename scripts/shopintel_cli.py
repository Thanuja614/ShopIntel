"""Enterprise operational CLI for ShopIntel database seeding, health checks, alerts, reports, and LOC audits."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

# Ensure project root is importable when executed as `python scripts/shopintel_cli.py`
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from automation.scheduler import run_automation_cycle
from backend.core.cache import cache
from backend.core.config import get_settings
from backend.core.mongo import doc_store
from backend.db.base import Base
from backend.db.models.auth import Business, User
from backend.db.models.catalog import Product
from backend.db.models.commerce import Customer, Order
from backend.db.session import SessionLocal
from backend.services.dataset_service import evaluate_business_data_quality
from database.seed import seed_default_accounts, seed_synthetic_dataset
from reporting.report_generator import generate_report_file
from scripts.count_loc import count_lines


def cmd_seed(db: Session) -> dict[str, Any]:
    """Initialize tables if needed and seed default RBAC accounts and synthetic dataset."""
    Base.metadata.create_all(bind=db.get_bind())
    business = seed_default_accounts(db)
    seed_synthetic_dataset(db, business_id=business.id)
    return {
        "status": "seeded",
        "business_id": business.id,
        "business_name": business.name,
        "products": db.query(Product).filter(Product.business_id == business.id).count(),
        "customers": db.query(Customer).filter(Customer.business_id == business.id).count(),
        "orders": db.query(Order).filter(Order.business_id == business.id).count(),
    }


def cmd_health(db: Session, business_id: int) -> dict[str, Any]:
    """Check relational database, cache backend, document store, and entity record counts."""
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        db_ok = False

    return {
        "status": "healthy" if db_ok else "degraded",
        "database_connected": db_ok,
        "environment": get_settings().app_env,
        "cache_backend": cache.backend_name,
        "document_store_backend": doc_store.backend_name,
        "counts": {
            "businesses": db.query(Business).count(),
            "users": db.query(User).count(),
            "products": db.query(Product).filter(Product.business_id == business_id).count(),
            "customers": db.query(Customer).filter(Customer.business_id == business_id).count(),
            "orders": db.query(Order).filter(Order.business_id == business_id).count(),
        },
    }


def cmd_audit_quality(db: Session, business_id: int) -> dict[str, Any]:
    """Run live data quality and anomaly inspection across products and customers."""
    return evaluate_business_data_quality(db, business_id)


def cmd_run_alerts(
    db: Session,
    business_id: int,
    low_stock_threshold: float | None = None,
    return_rate_threshold: float | None = None,
) -> dict[str, Any]:
    """Execute automation alert rules and store an executive snapshot."""
    thresholds: dict[str, float] = {}
    if low_stock_threshold is not None:
        thresholds["low_stock_skus"] = low_stock_threshold
    if return_rate_threshold is not None:
        thresholds["return_rate_spike"] = return_rate_threshold
    return run_automation_cycle(db, business_id=business_id, user_id=None, thresholds=thresholds)


def cmd_export_report(
    db: Session,
    business_id: int,
    report_type: str,
    export_format: str,
) -> dict[str, Any]:
    """Generate a downloadable CSV, XLSX, or PDF BI report."""
    record = generate_report_file(
        db=db,
        business_id=business_id,
        user_id=None,
        report_type=report_type,
        export_format=export_format,
    )
    return {
        "report_id": record.id,
        "title": record.title,
        "report_type": record.report_type,
        "export_format": record.export_format,
        "file_path": record.file_path,
    }


def cmd_loc_report(root: Path | None = None) -> dict[str, int]:
    """Count verified first-party source lines of code across repository modules."""
    return count_lines(root or ROOT_DIR)


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser for ShopIntel operations."""
    parser = argparse.ArgumentParser(prog="shopintel", description="ShopIntel operational analytics CLI")
    parser.add_argument("--business-id", type=int, default=1, help="Target business ID (default: 1)")

    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed", help="Initialize database schema and load default/synthetic data")
    sub.add_parser("health", help="Inspect database, cache, and document store health")
    sub.add_parser("audit-quality", help="Evaluate live catalog and customer data quality")

    alerts_p = sub.add_parser("run-alerts", help="Evaluate alert rules and record a KPI snapshot")
    alerts_p.add_argument("--low-stock-threshold", type=float, default=None)
    alerts_p.add_argument("--return-rate-threshold", type=float, default=None)

    export_p = sub.add_parser("export-report", help="Export a BI report in csv, xlsx, or pdf format")
    export_p.add_argument("--type", dest="report_type", default="executive_summary")
    export_p.add_argument("--format", dest="export_format", choices=["csv", "xlsx", "pdf"], default="csv")

    sub.add_parser("loc-report", help="Compute verified first-party LOC breakdown")
    return parser


def run_cli(argv: list[str] | None = None, db: Session | None = None) -> dict[str, Any]:
    """Execute parsed CLI subcommand and return structured output dictionary."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "loc-report":
        return cmd_loc_report()

    owns_session = db is None
    session = db or SessionLocal()
    try:
        if args.command == "seed":
            return cmd_seed(session)
        if args.command == "health":
            return cmd_health(session, args.business_id)
        if args.command == "audit-quality":
            return cmd_audit_quality(session, args.business_id)
        if args.command == "run-alerts":
            return cmd_run_alerts(
                session,
                args.business_id,
                low_stock_threshold=args.low_stock_threshold,
                return_rate_threshold=args.return_rate_threshold,
            )
        if args.command == "export-report":
            return cmd_export_report(session, args.business_id, args.report_type, args.export_format)
        raise ValueError(f"Unsupported command: {args.command}")
    finally:
        if owns_session:
            session.close()


def main() -> int:
    """CLI entrypoint printing formatted JSON output."""
    result = run_cli()
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
