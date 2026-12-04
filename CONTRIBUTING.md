# Contributing to ShopIntel

## Branching & Commit Convention
- `feature/<module-name>` (e.g., `feature/authentication`, `feature/sales-forecasting`, `feature/trend-prediction`)
- `bugfix/<issue>` (e.g., `bugfix/api-validation`)
- `improvement/<area>` (e.g., `improvement/dashboard-performance`)

## Quality Checks Before Opening a Pull Request
1. Run `ruff check backend analytics forecasting ml_engine recommendation_engine reporting database tests`
2. Run `pytest -v`
3. Run `cd frontend && npm run build && npm test`
4. Ensure synthetic datasets are marked `is_synthetic=True` and never presented as real transactions.

