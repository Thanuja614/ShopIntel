# ShopIntel Machine Learning Models & Evaluation Reference

Every predictive workspace in ShopIntel trains on live tenant SQL records, computes held-out evaluation metrics without fabrication, caches qualified artifacts using key prefix `analytics:<business_id>:*`, and returns an explicit `insufficient_data` status when minimum sample thresholds are unmet.

## 1. Multi-Model Sales Forecaster (`forecasting/sales_forecaster.py`)

- **Feature Engineering (`_build_time_features`)**: Linear day trend index, weekend indicator (`dow >= 5`), and cyclic Fourier sine/cosine encodings over weekly (`period=7`), monthly (`period=31`), and annual (`period=365.25`) frequencies.
- **Candidate Pool (`_evaluate_candidates`)**:
  1. `Ridge(alpha=2.0)`
  2. `RandomForestRegressor(n_estimators=120, max_depth=8, random_state=42)`
  3. `GradientBoostingRegressor(n_estimators=120, max_depth=4, random_state=42)`
  4. `XGBRegressor(n_estimators=120, max_depth=4, learning_rate=0.07, subsample=0.9, random_state=42)`
- **Selection Rule**: 80/20 chronological split (capped validation window up to 30 days). Models are sorted ascending by holdout RMSE; the lowest-RMSE estimator generates `daily_forecast`, aggregated weekly/monthly series, and confidence bands derived from validation residuals.
- **Cold-Start Guard**: Requires at least 14 historical orders (`status: "insufficient_data"` otherwise).

## 2. Customer Churn Classifier (`ml_engine/churn_predictor.py`)

- **Algorithm**: `RandomForestClassifier` trained over per-customer RFM and interaction-recency features.
- **Reported Metrics**: Accuracy, ROC-AUC, and normalized feature importances surfaced via `/intelligence/churn` and `/intelligence/model-registry`.
- **Cold-Start Guard**: Returns `status: "insufficient_data"` if the business has fewer than 10 customers.

## 3. Repeat Purchase & Loyalty Predictor (`ml_engine/purchase_predictor.py`)

- **Algorithm**: `GradientBoostingClassifier` predicting repeat purchase probability alongside composite 0–100 loyalty and retention scoring and high-value VIP / win-back prioritization.
- **Reported Metrics**: Accuracy and ROC-AUC on held-out split.
- **Cold-Start Guard**: Returns `status: "insufficient_data"` if the business has fewer than 10 customers.

## 4. SKU Return Rate Estimator (`ml_engine/return_predictor.py`)

- **Algorithm**: `RandomForestRegressor` using SKU unit price, gross margin percentage, empirical discount rate, and customer rating features to predict SKU return rates.
- **Reported Metrics**: Mean Absolute Error (`mae_pct_points`) and `r2_score`.

## 5. Trend Predictor & Recommender (`ml_engine/trend_predictor.py`, `recommendation_engine/recommender.py`)

- **Shopping Trends**: Computes 45-day vs. prior 45-day category revenue momentum and Linear Regression slopes over weekly SKU demand buckets (`emerging_products`), plus monthly seasonality indices and peak shopping windows.
- **Recommendation Engine**:
  - *Association Rule Mining*: Extracts frequent SKU pairs meeting `min_support` with `lift >= 1.05` (`compute_association_rules`).
  - *Item-Based Collaborative Filtering*: Builds Customer x Product quantity matrix, computes pairwise cosine similarity (`cosine_similarity`), blends popularity weighting, and falls back gracefully to top trending SKUs for cold-start visitors.

## 6. Sales Anomaly Detection & What-If Simulator (`ml_engine/anomaly_and_simulator.py`)

- **Anomaly Detection**: Combines daily revenue Z-scores (`|z| >= 2.2`) and `IsolationForest(contamination=0.04, random_state=42)` over daily revenue and order volume; requires at least 10 orders.
- **What-If Simulator**: Applies bounded constant-elasticity demand sensitivity (`demand_multiplier >= 0.25`, `effective_price_factor >= 0.30`) and diminishing-returns historical blended ROAS (`0.85` multiplier on incremental spend) to project orders, revenue, gross profit, and margin percentage.
