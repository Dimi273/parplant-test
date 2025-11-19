"""Shared FastAPI dependencies."""

from fastapi import Depends, HTTPException, status
from parlant_platform_common.multi_tenancy import get_tenant_id


async def require_tenant_auth() -> str:
    """
    Verify tenant authentication.

    Returns:
        tenant_id: Authenticated tenant ID

    Raises:
        HTTPException: If not authenticated (401 Unauthorized)
    """
    tenant_id = get_tenant_id()

    if not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    return tenant_id
