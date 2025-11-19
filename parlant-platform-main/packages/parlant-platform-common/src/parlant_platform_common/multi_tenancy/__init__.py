"""Multi-tenancy support for SaaS applications."""

from parlant_platform_common.multi_tenancy.context import (
    TenantContext,
    UserContext,
    clear_tenant_context,
    get_tenant_id,
    get_user_id,
    set_tenant_id,
    set_user_id,
)
from parlant_platform_common.multi_tenancy.dependencies import (
    TenantId,
    UserId,
    require_tenant_id,
    require_user_id,
)
from parlant_platform_common.multi_tenancy.middleware import (
    TenantHeaderMiddleware,
    TenantIsolationMiddleware,
    TenantMiddleware,
)
from parlant_platform_common.multi_tenancy.rls import (
    RLSFilter,
    RLSQueryBuilder,
    SoftDeleteRLSFilter,
    TenantRLSFilter,
)

__all__ = [
    # Context management
    "TenantContext",
    "UserContext",
    "set_tenant_id",
    "get_tenant_id",
    "set_user_id",
    "get_user_id",
    "clear_tenant_context",
    # Dependencies
    "TenantId",
    "UserId",
    "require_tenant_id",
    "require_user_id",
    # Middleware
    "TenantMiddleware",
    "TenantHeaderMiddleware",
    "TenantIsolationMiddleware",
    # Row-level security
    "RLSFilter",
    "TenantRLSFilter",
    "SoftDeleteRLSFilter",
    "RLSQueryBuilder",
]
