"""ShopIntel FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
from backend.core.config import get_settings
from backend.core.exceptions import register_exception_handlers
from backend.core.logging import logger
from backend.core.rate_limit import RateLimitMiddleware
from backend.db.base import Base
from backend.db.session import SessionLocal, engine
from database.seed import seed_default_accounts, seed_synthetic_dataset

settings = get_settings()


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

