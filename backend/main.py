"""ShopIntel FastAPI application entrypoint."""

import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

import backend.db.models
from backend.api.v1 import (
    admin,
    analytics,
    auth,
    automation,
    bi,
    catalog,
    commerce,
    datasets,
    intelligence,
    reports,
)
from backend.core.cache import cache
from backend.core.config import get_settings
from backend.core.exceptions import register_exception_handlers
from backend.core.logging import logger
from backend.core.mongo import doc_store
from backend.core.rate_limit import RateLimitMiddleware
from backend.db.base import Base
from backend.db.models.auth import Business, User
from backend.db.session import SessionLocal, engine
from database.seed import seed_default_accounts, seed_synthetic_dataset

settings = get_settings()
_START_TIME = time.monotonic()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize schema, default RBAC roles/accounts, and synthetic benchmark data on startup."""
    settings.ensure_directories()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        business = seed_default_accounts(db)
        seed_synthetic_dataset(db, business_id=business.id)
        logger.info("ShopIntel initialized successfully for business '%s'.", business.name)
    finally:
        db.close()
    yield


app = FastAPI(
    title="ShopIntel API",
    description="Enterprise E-Commerce Analytics and Shopping Trend Prediction Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware, max_requests_per_minute=settings.rate_limit_per_minute)
register_exception_handlers(app)

prefix = settings.api_v1_prefix
app.include_router(auth.router, prefix=prefix)
app.include_router(catalog.router, prefix=prefix)
app.include_router(commerce.router, prefix=prefix)
app.include_router(datasets.router, prefix=prefix)
app.include_router(analytics.router, prefix=prefix)
app.include_router(intelligence.router, prefix=prefix)
app.include_router(reports.router, prefix=prefix)
app.include_router(bi.router, prefix=prefix)
app.include_router(automation.router, prefix=prefix)
app.include_router(admin.router, prefix=prefix)


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok", "service": "shopintel-api"}


@app.get("/health/ready", tags=["System"])
def readiness_check() -> dict[str, Any]:
    """Readiness probe verifying SQL database connectivity and seeded tenants."""
    db_ok = True
    businesses = 0
    users = 0
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            businesses = db.query(Business).count()
            users = db.query(User).count()
    except SQLAlchemyError:
        db_ok = False

    return {
        "status": "ready" if db_ok else "unavailable",
        "database_connected": db_ok,
        "businesses": businesses,
        "users": users,
    }


@app.get("/health/metrics", tags=["System"])
def runtime_metrics() -> dict[str, Any]:
    """Lightweight operational diagnostics for monitoring integrations."""
    return {
        "service": "shopintel-api",
        "environment": settings.app_env,
        "uptime_seconds": round(time.monotonic() - _START_TIME, 2),
        "cache_backend": cache.backend_name,
        "cache_stats": cache.stats(),
        "document_store_backend": doc_store.backend_name,
    }

