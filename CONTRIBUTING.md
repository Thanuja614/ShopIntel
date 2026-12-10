# Contributing to ShopIntel

Thank you for contributing to ShopIntel. Follow these engineering workflow and quality gates to keep every pull request maintainable, verified, and production-ready.

## Branch & PR Conventions

Use descriptive, single-purpose feature branches:
- `feature/<module-or-capability>` — new backend services, ML engines, analytics, or frontend views
- `bugfix/<issue>` — deterministic defect fixes with regression tests
- `improvement/<area>` — performance optimizations, CI hygiene, or build tuning
- `test/<scope>` — isolated unit, integration, or RBAC/security test suites
- `docs/<topic>` — architecture, API reference, and operational documentation updates

## Local Verification Gates

Every pull request must pass all checks locally before opening against `main`:

```powershell
# 1. Python Lint (Ruff)
.\.venv\Scripts\python.exe -m ruff check backend analytics forecasting ml_engine recommendation_engine reporting automation database scripts tests

# 2. Backend & ML Test Suite (Pytest)
.\.venv\Scripts\python.exe -m pytest -v

# 3. Frontend Typecheck, Bundle Build & Component Tests
cd frontend
npm.cmd run build
npm.cmd test
```

## Database & Code Standards

- Schema changes require an Alembic migration in `database/migrations/versions/` checked with `alembic upgrade head`.
- Reuse shared query/validation helpers and keep route handlers thin (`backend/api/v1/` delegates business logic to `backend/services/`, `analytics/`, `forecasting/`, `ml_engine/`, or `recommendation_engine/`).
- Do not fabricate metrics, hardcode fallback dashboard values, or commit generated runtime artifacts under `data/` or `dist/`.
