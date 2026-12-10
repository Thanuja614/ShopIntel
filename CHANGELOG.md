# Changelog

All notable engineering milestones delivered across ShopIntel pull requests are documented below.

## Highlights Across PRs #1–#49

### Infrastructure, Schema & Operations
- **Alembic Schema Migrations (`PR #1`)**: Initialized 26-table relational schema (`cdde904d27b8`) with migration verification test.
- **System Readiness & Metrics (`PR #19`)**: Added `GET /health/ready` SQL readiness probe and `GET /health/metrics` runtime diagnostics.
- **Operational CLI & Benchmarks (`PR #11`, `PR #47`)**: Built `scripts/shopintel_cli.py` (`seed`, `health`, `audit-quality`, `run-alerts`, `export-report`, `loc-report`) and `scripts/benchmark_analytics.py` cold-cache pipeline timer.
- **CI Hygiene (`PR #18`)**: Expanded Ruff CI linting to cover `automation` and `scripts`.

### Backend APIs, Analytics & Machine Learning
- **Commerce & Catalog Lifecycle (`PR #2`, `#3`, `#20`, `#22`, `#23`)**: Added single-order detail, status updates, line-item returns with stock restock, payments ledger, SKU archive, price history tracking, inventory movement ledger, customer profile updates, category/supplier PATCH updates, and campaign lifecycle updates.
- **Extended Analytics (`PR #4`, `#24`, `#25`, `#26`, `#29`)**: Added Monthly Cohort Retention Matrix, Stock-Validated Cart Recovery Queue, Regional Country/City Sales Analytics, Channel Attribution & Margin Mix, and Supplier Procurement PO Cost recommendations.
- **Predictive Intelligence & Automation (`PR #5`, `#6`, `#17`, `#30`, `#31`, `#32`)**: Added Configurable Alert Rules & Snapshot Runner, Unified ML Model Registry + Retrain trigger, Single-SKU Price Elasticity Optimizer, Customer Next-Best-Offer recommender, Rolling Expanding-Window Forecast Backtester, and Pandas 4 datetime deprecation fixes.
- **Datasets & Admin Audit Governance (`PR #27`, `#28`)**: Added downloadable CSV dataset exports (`/datasets/export/{entity}`) and query-filtered + grouped Admin Audit Log summaries.

### Frontend UI & Performance
- **Enterprise Workspaces (`PR #7`–`#10`, `#39`–`#45`)**: Shipped Orders & Payments, ML Lab & Cohorts, Automation & Alert Rules, Catalog SKU Creation & Price History Modal, Channel/Geography Dashboard panels, Cart Recovery Queue, SKU Profit Optimizer curve, Next-Best-Offer modal card, Rolling Forecast CV panel, Audit Log Filters, and Campaign Status toggles.
- **Bundle Optimization (`PR #48`)**: Configured Vite Rollup `manualChunks` splitting `react-vendor`, `charts-vendor`, and `icons-vendor`, eliminating >500 kB chunk warnings.

### Testing & Documentation
- **Test Suites (`PR #12`–`#14`, `#33`–`#38`, `#46`)**: Expanded automated coverage across JWT/cache/rate-limit/docstore guards, ML cold-start & simulator bounds, 4-role RBAC matrix, dashboard filters, JSON dataset upload mapping, order stock guards & duplicate returns, all 9 BI report formats (`openpyxl` XLSX + PDF + CSV), BI saved views + FK constraints, and Vitest UI/API client suites.
- **Docs (`PR #15`, `#16`, `#49`)**: Authored `API_REFERENCE.md`, `ML_MODELS_AND_METRICS.md`, `DEPLOYMENT_GUIDE.md`, `SECURITY_AND_RBAC.md`, `CONTRIBUTING.md`, and `CHANGELOG.md`.
