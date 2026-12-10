# ShopIntel — E-Commerce Analytics & Shopping Trend Prediction Platform

ShopIntel is an enterprise-oriented e-commerce analytics, machine learning forecasting, competitor intelligence, pricing optimization, inventory planning, and BI reporting platform built with FastAPI, SQLAlchemy, Scikit-learn, XGBoost, and React + TypeScript.

## Core & Expanded Modules

- **Authentication & RBAC (`admin`, `business_owner`, `analyst`, `staff`)**: Bcrypt password hashing, JWT access & refresh token rotation, session tracking, login history, and single-use password reset tokens.
- **Executive Business Dashboard**: Date-range, category, and segment filtering, dual-axis revenue/order trajectory, period comparison, channel attribution & gross margin mix, regional geography concentration, product rankings, recent activities, and live alert feed.
- **Advanced Business Insights Hub (`/app/insights`)**: Data-backed insights across sales, customer retention, demand trends, inventory risks, returns, and competitive pricing.
- **Customer Purchase & Retention Intelligence**: Quantile RFM segmentation, K-Means clustering, projected CLV, loyalty scoring (0–100), Gradient Boosting repeat purchase probability, Random Forest churn prediction, and inactive customer win-back queue.
- **Product Performance, Lifecycle (PLM), Returns & Funnel**: Introduction/Growth/Maturity/Decline lifecycle classification, return & refund analytics, return reason breakdown, return fraud/velocity indicators, Random Forest return rate prediction, and cart funnel diagnostics.
- **Smart Pricing & Competitor Intelligence**: Competitor price indexing, category price comparison, competitor stockout opportunities, discount tier margin effectiveness, empirical price elasticity, historical price ledger, and What-If margin simulator.
- **Multi-Model Sales Forecasting & Anomaly Detection**: Benchmarks Ridge, Random Forest, Gradient Boosting, and XGBoost on holdout validation alongside IsolationForest daily anomaly detection.
- **Shopping Trend Prediction & Recommendation Engine**: 12-month seasonal demand index, peak windows, emerging SKU slopes, Apriori co-purchase rules, and cosine similarity recommendations.
- **Inventory Planning & Supplier Performance**: Days-of-supply, restock confirmation workflow, supplier lead times, reliability scoring, and delay risk alerts.
- **BI Workspace & Advanced Data Management**: Interactive multi-KPI comparison builder, saved analytics views, PDF/Excel/CSV custom report builder, dataset version history, and data processing activity logs.
- **Orders, Payments, ML Registry, Cohorts & Automation**: Order fulfillment & line-item return workflow (`/app/orders`), live 4-model ML Evaluation Lab + Monthly Cohort Retention heatmap (`/app/ml-lab`), Catalog SKU/Price History + Movement Ledger (`/app/products`), Single-SKU Profit Optimizer, Rolling Forecast Cross-Validation Backtester, Stock-Validated Cart Recovery Queue, Customer Next-Best-Offer cards, and configurable Automation Alert Rules (`/app/automation`).
- **Operational CLI & Benchmarks**: [scripts/shopintel_cli.py](scripts/shopintel_cli.py) (`seed`, `health`, `audit-quality`, `run-alerts`, `export-report`, `loc-report`) and [scripts/benchmark_analytics.py](scripts/benchmark_analytics.py) cold-cache latency profiler.

## Technical Documentation
- [Architecture Overview](documentation/ARCHITECTURE.md)
- [REST API Reference](documentation/API_REFERENCE.md)
- [ML Models & Metrics](documentation/ML_MODELS_AND_METRICS.md)
- [Deployment & Operations Guide](documentation/DEPLOYMENT_GUIDE.md)
- [Security & RBAC Model](documentation/SECURITY_AND_RBAC.md)
- [Contributing Guide](CONTRIBUTING.md)
- [Release Changelog](CHANGELOG.md)

> [!NOTE]
> The seeded demo dataset is explicitly labeled (`is_synthetic=true`) and is never presented as real customer transactions.

## Quick Start (Local Development)

```powershell
# 1. Backend
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000

# 2. Frontend
cd frontend
npm.cmd run dev
```

### Demo Credentials
- **Admin**: `admin@shopintel.io` / `Admin123!`
- **Business Owner**: `owner@shopintel.io` / `Owner123!`
- **Analyst**: `analyst@shopintel.io` / `Analyst123!`
- **Staff**: `staff@shopintel.io` / `Staff123!`

## Automated Verification & Benchmark Commands
```powershell
.\.venv\Scripts\python.exe -m ruff check backend analytics forecasting ml_engine recommendation_engine reporting automation database scripts tests
.\.venv\Scripts\python.exe -m pytest -v
cd frontend; npm.cmd run build; npm.cmd test
.\.venv\Scripts\python.exe scripts/benchmark_analytics.py
.\.venv\Scripts\python.exe scripts/count_loc.py
```
