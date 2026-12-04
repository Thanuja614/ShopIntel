# ShopIntel — E-Commerce Analytics & Shopping Trend Prediction Platform

ShopIntel is an enterprise-oriented e-commerce analytics, machine learning forecasting, customer intelligence, inventory planning, and BI reporting platform built with FastAPI, SQLAlchemy, Scikit-learn, XGBoost, and React + TypeScript.

## Core Capabilities

- **Authentication & RBAC (`admin`, `business_owner`, `analyst`, `staff`)**: Bcrypt password hashing, JWT access & refresh token rotation, session tracking, login history, and single-use password reset tokens.
- **Business Analytics Dashboard**: Revenue, orders, AOV, gross margin, period-over-period comparison, custom date filtering, channel breakdown, and customer acquisition analytics.
- **Customer Behavior & Churn ML**: Quantile RFM segmentation, K-Means smart behavioral clustering, projected CLV, retention cohorts, purchase history inspection, and Random Forest churn probability scoring.
- **Product Performance & Cart Funnel**: Best/least-performing SKUs, category profitability, conversion & return rates, purchase journey funnel, cart abandonment detection, and payment failure diagnostics.
- **Multi-Model Sales Forecasting**: Trains and evaluates **Ridge Regression**, **Random Forest**, **Gradient Boosting**, and **XGBoost** on holdout validation (MAE, RMSE, MAPE, confidence intervals) and dynamically selects the winning model.
- **Shopping Trend Prediction**: 12-month seasonal demand index, festival/peak windows, emerging SKU demand velocity slopes, and category momentum forecasting.
- **Recommendation & Association Mining Engine**: Apriori-style co-purchase association rules (support, confidence, lift), item-based cosine similarity collaborative filtering, and trend-weighted recommendations.
- **Intelligent Inventory & Marketing ROI**: Days-of-supply, annualized turnover, low-stock alerts, overstock detection, suggested restock quantities, campaign ROAS/ROI/CAC, and discount impact analysis.
- **What-If Business Simulator & Sales Anomaly Detection**: IsolationForest + Z-score anomaly detection, constant-elasticity pricing/discount/marketing simulation, and automated executive insights.
- **Dataset Management & BI Reporting**: CSV, Excel (`.xlsx`), and JSON ingestion with column mapping, missing-value handling, duplicate detection, data quality scoring, version tracking, and downloadable PDF/Excel/CSV reports.

> [!NOTE]
> The seeded demo dataset is explicitly labeled (`is_synthetic=true` and `"Synthetic E-Commerce Benchmark Dataset (Demo Only)"`) and is never presented as real customer transactions.

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLite local fallback)
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000
```
API docs are served at `http://127.0.0.1:8000/docs`.

### 2. Frontend (React + TypeScript + Vite)
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Open `http://localhost:5173`.

### Demo Credentials
- **Admin**: `admin@shopintel.io` / `Admin123!`
- **Business Owner**: `owner@shopintel.io` / `Owner123!`
- **Analyst**: `analyst@shopintel.io` / `Analyst123!`
- **Staff**: `staff@shopintel.io` / `Staff123!`

## Docker Deployment (PostgreSQL + Redis + MongoDB)
```bash
docker compose up --build
```

## Running Automated Tests & LOC Verification
```powershell
# Backend unit & integration tests
.\.venv\Scripts\python.exe -m pytest -v

# Frontend typecheck, build & Vitest suite
cd frontend
npm.cmd run build
npm.cmd test

# Verified first-party LOC breakdown
.\.venv\Scripts\python.exe scripts/count_loc.py
```
