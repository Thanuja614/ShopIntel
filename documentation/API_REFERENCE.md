# ShopIntel REST API Reference

Base prefix: `/api/v1` (OpenAPI interactive schema served at `/docs` and `/openapi.json`).
All protected endpoints require an `Authorization: Bearer <access_token>` JWT signed with `HS256` whose `UserSession.jti` is not revoked.

## 0. System Health & Runtime Probes (Root)

- `GET /health` — Basic liveness probe (`{"status": "ok", "service": "shopintel-api"}`).
- `GET /health/ready` — Readiness probe validating SQL connectivity plus seeded business and user counts.
- `GET /health/metrics` — Operational diagnostics reporting uptime, active cache backend/stats, and document store backend.

## 1. Authentication & Profile (`/api/v1/auth`)

| Method | Path | Access | Purpose |
|---|---|---|---|
| `POST` | `/auth/register` | Public | Register user account and return access + refresh JWT pair |
| `POST` | `/auth/login` | Public | Authenticate email/password and record login activity |
| `POST` | `/auth/refresh` | Public | Rotate refresh token for a new access + refresh pair |
| `POST` | `/auth/logout` | Authenticated | Revoke the active session `jti` |
| `POST` | `/auth/forgot-password` | Public | Issue single-use password reset token |
| `POST` | `/auth/reset-password` | Public | Complete password reset using issued token |
| `GET` | `/auth/me` | Authenticated | Return active user profile and role |
| `PATCH` | `/auth/me` | Authenticated | Update user profile details |
| `POST` | `/auth/change-password` | Authenticated | Change password after verifying current secret |
| `GET` | `/auth/sessions` | Authenticated | List active/revoked sessions for user |
| `GET` | `/auth/login-history` | Authenticated | Return recent IP and User-Agent login history |

## 2. Catalog & Inventory (`/api/v1/catalog`)

| Method | Path | Roles | Purpose |
|---|---|---|---|
| `GET` | `/catalog/categories` | All authenticated | List business categories |
| `POST` | `/catalog/categories` | `admin`, `business_owner`, `staff` | Create product category |
| `PATCH` | `/catalog/categories/{category_id}` | `admin`, `business_owner`, `staff` | Update category name/slug or description |
| `GET` | `/catalog/suppliers` | All authenticated | List suppliers and lead times |
| `POST` | `/catalog/suppliers` | `admin`, `business_owner`, `staff` | Register supplier |
| `PATCH` | `/catalog/suppliers/{supplier_id}` | `admin`, `business_owner`, `staff` | Update supplier lead times or reliability score |
| `GET` | `/catalog/products` | All authenticated | Search and paginate catalog SKUs |
| `POST` | `/catalog/products` | `admin`, `business_owner`, `staff` | Create SKU with initial inventory ledger entry |
| `PATCH` | `/catalog/products/{product_id}` | `admin`, `business_owner`, `staff` | Update price/metadata and log price history |
| `DELETE` | `/catalog/products/{product_id}` | `admin`, `business_owner` | Soft-archive SKU cleanly |
| `GET` | `/catalog/products/{product_id}/price-history` | All authenticated | Retrieve historical price changes for a SKU |
| `POST` | `/catalog/inventory/adjust` | `admin`, `business_owner`, `staff` | Adjust stock on hand and record `InventoryMovement` |
| `GET` | `/catalog/inventory/movements` | All authenticated | Immutable ledger of stock adjustments, orders, and returns |

## 3. Commerce, Orders, Carts & Campaigns (`/api/v1/commerce`)

| Method | Path | Roles | Purpose |
|---|---|---|---|
| `GET` | `/commerce/customers` | All authenticated | Search & paginate customers with LTV/segment info |
| `POST` | `/commerce/customers` | `admin`, `business_owner`, `staff`, `analyst` | Create customer record |
| `GET` | `/commerce/customers/{customer_id}` | All authenticated | Retrieve single customer profile |
| `PATCH` | `/commerce/customers/{customer_id}` | `admin`, `business_owner`, `staff` | Update customer contact fields or segment override |
| `GET` | `/commerce/orders` | All authenticated | Paginate orders |
| `POST` | `/commerce/orders` | `admin`, `business_owner`, `staff` | Place order with stock validation & ledger deduction |
| `GET` | `/commerce/orders/{order_id}` | All authenticated | Fetch single order header + line items |
| `PATCH` | `/commerce/orders/{order_id}/status` | `admin`, `business_owner`, `staff` | Update order fulfillment status |
| `POST` | `/commerce/orders/{order_id}/return` | `admin`, `business_owner`, `staff` | Process line-item return, refund, restock & audit entry |
| `GET` | `/commerce/payments` | All authenticated | Paginated payment & transaction records |
| `POST` | `/commerce/cart-events` | `admin`, `business_owner`, `staff` | Log shopping cart / abandonment event |
| `GET` | `/commerce/campaigns` | All authenticated | List marketing campaigns |
| `POST` | `/commerce/campaigns` | `admin`, `business_owner`, `analyst` | Launch or record a marketing campaign |
| `PATCH` | `/commerce/campaigns/{campaign_id}` | `admin`, `business_owner`, `analyst` | Update campaign status, budget, or metrics |

## 4. Analytics Workspaces (`/api/v1/analytics`)

- `GET /analytics/dashboard` — Executive KPIs, monthly/yearly trajectories, channel mix, customer acquisition, recent activities.
- `GET /analytics/comparison` — Current N-day vs. prior N-day period deltas.
- `GET /analytics/customers` & `GET /analytics/customers/{customer_id}/history` — RFM quantile segmentation, K-Means clusters, and per-customer ledger.
- `GET /analytics/products` — SKU margin, units, conversion %, return %, and stock on hand.
- `GET /analytics/cart-funnel` — Stage progression and frequently abandoned SKUs.
- `GET /analytics/inventory` — Days of supply, low-stock and overstock flags, suggested restock quantities.
- `GET /analytics/marketing` — Campaign ROI, ROAS, CAC, and discount vs. full-price comparison.
- `GET /analytics/competitors` & `POST /analytics/competitors` — Competitor SKU pricing and stockout tracking.
- `GET /analytics/pricing` — Discount tier effectiveness, elasticity signals, and price sensitivity.
- `GET /analytics/lifecycle` — Introduction, Growth, Maturity, and Decline PLM classification.
- `GET /analytics/returns` — Return reason breakdown and high-velocity fraud signal screening.
- `GET /analytics/suppliers` — Supplier reliability and delay tracking.
- `GET /analytics/cohorts` — Monthly buyer acquisition cohort retention matrix (`M0..Mn`).
- `GET /analytics/cart-recovery` — Stock-verified abandoned cart recovery queue and SKU eligibility.
- `GET /analytics/geography` — Country and city revenue share, AOV, and repeat buyer rates.
- `GET /analytics/channels` — Channel revenue share, gross margin contribution, and promo dependency.

## 5. ML & Predictive Intelligence (`/api/v1/intelligence`)

- `GET /intelligence/forecast` & `GET /intelligence/forecast/backtest` — Multi-horizon demand/revenue forecast and 2-fold rolling CV backtester (`Ridge`, `RandomForest`, `GradientBoosting`, `XGBoost`).
- `GET /intelligence/trends` — Seasonal indices, category momentum, emerging SKU slopes, and peak shopping windows.
- `GET /intelligence/churn` — Customer churn probability classification (`RandomForestClassifier`).
- `GET /intelligence/recommendations` & `GET /intelligence/association-rules` — Cosine item similarity and Apriori co-purchase rules.
- `GET /intelligence/anomalies` — Daily Z-score + `IsolationForest` anomaly detection.
- `POST /intelligence/what-if` — Constant-elasticity + diminishing-returns What-If financial simulator.
- `GET /intelligence/insights` — Data-backed narrative business insight engine.
- `GET /intelligence/purchase-prediction` — `GradientBoostingClassifier` repeat purchase probabilities and loyalty scores.
- `GET /intelligence/return-prediction` — `RandomForestRegressor` per-SKU return rate prediction.
- `GET /intelligence/model-registry` & `POST /intelligence/retrain` — Cross-model evaluation registry and cache-clearing retrain trigger.
- `POST /intelligence/optimize-sku-price` — Single-SKU elasticity curve & profit-maximizing price optimizer.
- `GET /intelligence/next-best-offer/{customer_id}` — Personalized Win-Back / Retention / VIP Next-Best-Offer recommender.

## 6. Datasets, BI, Reporting, Automation & Admin

- `/api/v1/datasets`: `GET /`, `POST /upload`, `GET /quality`, `GET /logs`, `POST /seed-synthetic`, `GET /export/{entity}` (`products`/`customers`/`orders` CSV)
- `/api/v1/bi`: `GET /kpi-comparison`, `GET /views`, `POST /views`, `DELETE /views/{view_id}`
- `/api/v1/reports`: `GET /`, `POST /generate` (`csv`/`xlsx`/`pdf`), `GET /{report_id}/download`
- `/api/v1/automation`: `GET /rules`, `POST /run`, `GET /snapshots`
- `/api/v1/admin`: `GET /overview`, `GET /users`, `PATCH /users/{user_id}`, `GET /roles`, `GET /businesses`, `POST /businesses`, `GET /audit-logs` (`?action&resource_type&user_id`), `GET /audit-logs/summary`, `GET /login-activities`, `GET /notifications`, `POST /notifications/{id}/read`, `POST /cache/clear`
