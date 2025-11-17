# pylint: disable=unused-import, duplicate-code
from .base import (
    AuditedBaseModel,
    AuditMixin,
    Base,
    BaseModel,
    QueryFilterMixin,
    SoftDeleteBaseModel,
    SoftDeleteMixin,
    TenantBaseModel,
    TenantMixin,
    TenantSoftDeleteBaseModel,
    TimestampMixin,
    UUIDMixin,
    VersionMixin,
    create_indexes_for_foreign_keys,
    get_table_name,
)
from .models import (
    CannedResponse,
    Cart,
    Customer,
    CustomerTier,
    Guideline,
    Interaction,
    Journey,
    Order,
    OrderItem,
    Payment,
    Product,
    ProductRelation,
    Promotion,
    Shipping,
    Ticket,
    Tool,
)
from .session import (
    DatabaseManager,
    close_database,
    create_test_database_manager,
    get_database_manager,
    get_session,
    get_tenant_session,
    get_tenant_session_dep,
    init_database,
    set_tenant_context,
    transaction,
    truncate_tables,
)

__all__ = [
    # Base classes
    "Base",
    "BaseModel",
    "TenantBaseModel",
    "SoftDeleteBaseModel",
    "TenantSoftDeleteBaseModel",
    "AuditedBaseModel",
    # Mixins
    "TimestampMixin",
    "SoftDeleteMixin",
    "TenantMixin",
    "UUIDMixin",
    "AuditMixin",
    "VersionMixin",
    "QueryFilterMixin",
    # Helpers
    "get_table_name",
    "create_indexes_for_foreign_keys",
    # Product models
    "Product",
    "ProductRelation",
    "Promotion",
    # Customer models
    "Customer",
    "CustomerTier",
    # Order models
    "Order",
    "OrderItem",
    "Payment",
    "Shipping",
    "Cart",
    # Interaction models
    "Interaction",
    "Ticket",
    "Journey",
    # Agent models
    "Guideline",
    "CannedResponse",
    "Tool",
    # Session management
    "DatabaseManager",
    "init_database",
    "get_database_manager",
    "get_session",
    "get_tenant_session",
    "get_tenant_session_dep",
    "close_database",
    "set_tenant_context",
    "transaction",
    # Testing
    "create_test_database_manager",
    "truncate_tables",
]
