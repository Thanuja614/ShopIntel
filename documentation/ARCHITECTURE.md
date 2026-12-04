# ShopIntel Architecture Overview

## Layered Structure
- `backend/`: FastAPI application, RBAC security, SQLAlchemy ORM models (`auth`, `catalog`, `commerce`, `intelligence`), Pydantic v2 schemas, caching (`Redis` with thread-safe in-memory TTL fallback), document store (`MongoDB` with local JSONL fallback), and rate-limiting middleware.
- `analytics/`: Business KPIs, period comparison, product/category profitability, cart funnel, inventory velocity, marketing attribution, and customer RFM + K-Means segmentation.
- `forecasting/`: Time-series feature engineering + multi-model evaluation (Ridge, RandomForest, GradientBoosting, XGBoost).
- `ml_engine/`: Seasonal & emerging trend prediction, Random Forest churn risk classification, IsolationForest anomaly detection, What-If simulator, and automated executive insights.
- `recommendation_engine/`: Apriori co-purchase association mining and cosine-similarity collaborative filtering.
- `reporting/`: Downloadable CSV, styled multi-sheet Excel (`.xlsx`), and PDF (`.pdf`) report generation.
- `database/`: Alembic migration configuration (`alembic.ini`, `database/migrations/`) and idempotent RBAC + synthetic benchmark seeder (`database/seed.py`).
- `frontend/`: React 18 + TypeScript + Vite + Tailwind CSS v4 + Recharts enterprise workspace.

