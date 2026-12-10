# ShopIntel Deployment & Operations Guide

## 1. Local Development Setup

### Prerequisites
- Python 3.13+ (`uv` or `.venv` virtual environment)
- Node.js 20+ with `npm`
- Optional production backing stores: PostgreSQL 16, Redis 7, MongoDB 7 (falls back cleanly to SQLite, in-memory TTL cache, and local JSONL document store when disabled in `.env`)

### Database Migrations (Alembic)
Schema versions are managed in `database/migrations/` (initial 26-table schema revision `cdde904d27b8`):

```powershell
# Apply latest schema to DATABASE_URL (defaults to sqlite:///./data/shopintel.db in alembic.ini)
.\.venv\Scripts\python.exe -m alembic upgrade head
```

### Operational CLI (`scripts/shopintel_cli.py`)
```powershell
.\.venv\Scripts\python.exe scripts/shopintel_cli.py seed
.\.venv\Scripts\python.exe scripts/shopintel_cli.py health
.\.venv\Scripts\python.exe scripts/shopintel_cli.py audit-quality
.\.venv\Scripts\python.exe scripts/shopintel_cli.py run-alerts --low-stock-threshold 1
.\.venv\Scripts\python.exe scripts/shopintel_cli.py export-report --type executive_summary --format pdf
.\.venv\Scripts\python.exe scripts/shopintel_cli.py loc-report
```

## 2. Docker Compose Stack (`docker-compose.yml`)

The included multi-service topology wires 5 containers:
- `postgres`: PostgreSQL 16 (`shopintel` database, health-checked via `pg_isready`)
- `redis`: Redis 7 cache & invalidation store (`REDIS_ENABLED=true`)
- `mongodb`: MongoDB 7 document store (`MONGO_ENABLED=true`)
- `backend`: FastAPI application served on port `8000` (`docker/Dockerfile.backend`)
- `frontend`: Compiled Vite React SPA served behind nginx on port `5173` (`docker/Dockerfile.frontend`)

```bash
docker compose up --build -d
```

Before exposing containers to external traffic, set a 256-bit cryptographically random `SECRET_KEY`, restrict `CORS_ORIGINS`, and override default PostgreSQL credentials in environment configuration.
