# ShopIntel Architecture Overview

## Layered Structure
- `backend/`: FastAPI application (`main.py`), pure-ASGI rate limiter, RBAC security, SQLAlchemy 2.0 ORM models (`auth`, `catalog`, `commerce`, `intelligence`), Pydantic v2 schemas, caching (`Redis` + TTL fallback), document store (`MongoDB` + JSONL fallback), and v1 API routers (`auth`, `catalog`, `commerce`, `datasets`, `analytics`, `intelligence`, `reports`, `bi`, `admin`).
- `analytics/`: Business dashboard & marketing attribution (`business_analytics.py`), customer RFM & K-Means (`customer_intelligence.py`), competitor intelligence (`competitor_intelligence.py`), smart pricing (`pricing_analytics.py`), product lifecycle (`lifecycle_analytics.py`), returns & fraud indicators (`returns_analytics.py`), and supplier performance (`supplier_analytics.py`).
- `forecasting/`: Time-series feature engineering + multi-model evaluation (Ridge, RandomForest, GradientBoosting, XGBoost).
- `ml_engine/`: Seasonal & emerging trend prediction (`trend_predictor.py`), churn classification (`churn_predictor.py`), repeat purchase & loyalty ML (`purchase_predictor.py`), SKU return rate prediction (`return_predictor.py`), and anomaly detection / What-If simulator / insights (`anomaly_and_simulator.py`).
- `recommendation_engine/`: Apriori co-purchase association mining and cosine-similarity collaborative filtering.
- `reporting/`: Downloadable CSV, multi-sheet Excel (`.xlsx`), and PDF (`.pdf`) report generation across 9 domains.
- `database/`: Alembic migration config (`alembic.ini`, `database/migrations/`) and idempotent RBAC + synthetic benchmark seeder (`database/seed.py`).
- `frontend/`: React 18 + TypeScript + Vite + Tailwind CSS v4 + Recharts commercial workspace.
