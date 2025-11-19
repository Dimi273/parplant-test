"""FastAPI dependencies for multi-tenancy support."""

from typing import Annotated

from fastapi import Depends, HTTPException, status

from parlant_platform_common.multi_tenancy.context import get_tenant_id, get_user_id


def require_tenant_id() -> str:
    """
    FastAPI dependency that requires tenant context to be set.

    Returns:
        Tenant ID from context

    Raises:
        HTTPException: If tenant context is not available
    """
    tenant_id = get_tenant_id()
    if not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tenant context not available. Authentication required.",
        )
    return tenant_id


def require_user_id() -> str:
    """
    FastAPI dependency that requires user context to be set.

    Returns:
        User ID from context

    Raises:
        HTTPException: If user context is not available
    """
    user_id = get_user_id()
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User context not available. Authentication required.",
        )
    return user_id


# Type aliases for cleaner endpoint signatures
TenantId = Annotated[str, Depends(require_tenant_id)]
UserId = Annotated[str, Depends(require_user_id)]
