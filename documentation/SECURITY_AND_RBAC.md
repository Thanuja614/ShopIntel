# ShopIntel Security Architecture & RBAC Model

## 1. Authentication & Session Lifecycle

- **Password Storage (`backend/core/security.py`)**: Bcrypt with 12 salt rounds (`hash_password` / `verify_password`). Verification handles malformed hash strings without unhandled exceptions.
- **Token Architecture**:
  - Access JWT (`type="access"`, default 60 min expiration) and Refresh JWT (`type="refresh"`, default 7 days expiration) signed with `HS256`.
  - Every token includes a unique `jti` identifier tracked in `UserSession`.
  - `POST /api/v1/auth/logout` revokes `UserSession.is_revoked` (`get_current_user` validates revocation status on every request).
  - `POST /api/v1/auth/refresh` validates and rotates tokens, while `/auth/forgot-password` and `/auth/reset-password` use SHA-256 hashed single-use reset tokens (`hash_token`).

## 2. Role-Based Access Control (`backend/api/deps.py`)

`require_roles(*allowed_roles)` enforces strict endpoint permissions:

| Role | Scope & Permissions |
|---|---|
| `admin` | Full cross-business access, user/role administration, business creation, cache flush, SKU archival, data import, and analytics |
| `business_owner` | Tenant management, user updates within business, SKU creation & archival, order/return execution, reporting, and automation rules |
| `analyst` | Read/write analytics workspaces, campaign creation, automation snapshot runs, BI saved views, dataset audits, and exports |
| `staff` | Day-to-day catalog (`POST /catalog/products`, `PATCH /catalog/products/{id}`), stock adjustments, order fulfillment/returns, and read analytics |

## 3. Edge Protection, Data Validation & Auditability

- **Sliding-Window Rate Limiter (`backend/core/rate_limit.py`)**: Pure-ASGI thread-safe 60-second sliding-window throttle returning structured JSON `429 rate_limit_exceeded` responses once `RATE_LIMIT_PER_MINUTE` is reached (with health/OpenAPI bypass).
- **Parameterized Queries & Input Bounds**: All queries execute through SQLAlchemy ORM/Core bindings and strict Pydantic v2 models (`Field(...)` numeric/length ranges).
- **Immutable Audit Ledger (`backend/services/audit_service.py`)**: High-impact mutations (order creation, status updates, line-item returns, SKU creation/archival, inventory adjustments, dataset imports) write structured JSON trails into `AuditLog`.
