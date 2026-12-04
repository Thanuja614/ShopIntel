"""Export all SQLAlchemy ORM models so Alembic and metadata.create_all discover them."""

from backend.db.models.auth import (
    Business,
    LoginActivity,
    PasswordResetToken,
    Permission,
    Role,
    RolePermission,
    User,
    UserSession,
)
from backend.db.models.catalog import Category, Inventory, InventoryMovement, Product, Supplier
from backend.db.models.commerce import (
    CartActivity,
    Customer,
    CustomerInteraction,
    Order,
    OrderItem,
    PaymentTransaction,
    ShoppingCart,
)
from backend.db.models.intelligence import (
    AnalyticsResult,
    AuditLog,
    ForecastingResult,
    MarketingCampaign,
    Notification,
    RecommendationRecord,
    ReportRecord,
    UploadedDataset,
)

__all__ = [
    "AnalyticsResult",
    "AuditLog",
    "Business",
    "CartActivity",
    "Category",
    "Customer",
    "CustomerInteraction",
    "ForecastingResult",
    "Inventory",
    "InventoryMovement",
    "LoginActivity",
    "MarketingCampaign",
    "Notification",
    "Order",
    "OrderItem",
    "PasswordResetToken",
    "PaymentTransaction",
    "Permission",
    "Product",
    "RecommendationRecord",
    "ReportRecord",
    "Role",
    "RolePermission",
    "ShoppingCart",
    "Supplier",
    "UploadedDataset",
    "User",
    "UserSession",
]

