"""FastAPI dependencies for multi-tenancy support."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from parlant_platform_common.multi_tenancy.context import get_tenant_id, get_user_id


def require_tenant_id(request: Request) -> str:
    """
    FastAPI dependency that requires tenant context to be set.

    WORKAROUND: Checks both ContextVar and request.state for tenant_id.
    This handles edge cases with multipart/form-data where FastAPI may
    lose ContextVar when parsing files in threadpool.

    Args:
        request: FastAPI Request object (injected automatically)

    Returns:
        Tenant ID from context or request state

    Raises:
        HTTPException: If tenant context is not available
    """
    # Try ContextVar first (normal case)
    tenant_id = get_tenant_id()

    # Fallback to request.state (multipart form data case)
    if not tenant_id and hasattr(request.state, "tenant_id"):
        tenant_id = request.state.tenant_id

    if not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tenant context not available. Authentication required.",
        )
    return tenant_id


def require_user_id(request: Request) -> str:
    """
    FastAPI dependency that requires user context to be set.

    WORKAROUND: Checks both ContextVar and request.state for user_id.
    This handles edge cases with multipart/form-data where FastAPI may
    lose ContextVar when parsing files in threadpool.

    Args:
        request: FastAPI Request object (injected automatically)

    Returns:
        User ID from context or request state

    Raises:
        HTTPException: If user context is not available
    """
    # Try ContextVar first (normal case)
    user_id = get_user_id()

    # Fallback to request.state (multipart form data case)
    if not user_id and hasattr(request.state, "user_id"):
        user_id = request.state.user_id

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User context not available. Authentication required.",
        )
    return user_id


# Type aliases for cleaner endpoint signatures
TenantId = Annotated[str, Depends(require_tenant_id)]
UserId = Annotated[str, Depends(require_user_id)]
