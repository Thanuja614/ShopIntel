"""Alembic database migration tests."""

import tempfile
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_alembic_upgrade_head_creates_all_tables() -> None:
    tmp_dir = Path(tempfile.mkdtemp(prefix="shopintel_mig_"))
    db_url = f"sqlite:///{tmp_dir / 'mig_test.db'}"
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(cfg, "head")

    engine = create_engine(db_url)
    tables = set(inspect(engine).get_table_names())
    expected = {
        "users",
        "roles",
        "businesses",
        "categories",
        "products",
        "inventory",
        "customers",
        "orders",
        "order_items",
        "competitor_products",
        "product_price_history",
        "saved_analytics_views",
        "data_processing_logs",
    }
    assert expected.issubset(tables)
    engine.dispose()
