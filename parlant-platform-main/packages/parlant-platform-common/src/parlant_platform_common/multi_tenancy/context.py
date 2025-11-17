"""Tenant context management for multi-tenancy support."""

from contextvars import ContextVar
from typing import Any, Optional

from pydantic import BaseModel


class UserContext(BaseModel):
    """User context information stored during request processing."""

    sub: str
    tenant_id: str
    email: Optional[str] = None
    scopes: list[str] = []
    iat: Optional[int] = None
    exp: Optional[int] = None
    extra: dict[str, Any] = {}


# Context variable to store tenant ID during request processing
_tenant_id_var: ContextVar[Optional[str]] = ContextVar("tenant_id", default=None)

# Context variable to store user ID during request processing
_user_id_var: ContextVar[Optional[str]] = ContextVar("user_id", default=None)

# Context variable to store full user info
_user_context_var: ContextVar[Optional[UserContext]] = ContextVar(
    "user_context", default=None
)


class TenantContext:
    """Manages tenant context for multi-tenancy."""

    @staticmethod
    def set_tenant_id(tenant_id: str) -> None:
        """
        Set the current tenant ID in context.

        Args:
            tenant_id: Tenant identifier
        """
        _tenant_id_var.set(tenant_id)

    @staticmethod
    def get_tenant_id() -> Optional[str]:
        """
        Get the current tenant ID from context.

        Returns:
            Tenant ID or None if not set
        """
        return _tenant_id_var.get()

    @staticmethod
    def set_user_id(user_id: str) -> None:
        """
        Set the current user ID in context.

        Args:
            user_id: User identifier
        """
        _user_id_var.set(user_id)

    @staticmethod
    def get_user_id() -> Optional[str]:
        """
        Get the current user ID from context.

        Returns:
            User ID or None if not set
        """
        return _user_id_var.get()

    @staticmethod
    def set_user_context(context: UserContext) -> None:
        """
        Set the full user context (claims, scopes, etc).

        Args:
            context: UserContext with user information
        """
        _user_context_var.set(context)

    @staticmethod
    def get_user_context() -> Optional[UserContext]:
        """
        Get the full user context.

        Returns:
            UserContext or None
        """
        return _user_context_var.get()

    @staticmethod
    def clear_context() -> None:
        """Clear all context variables."""
        _tenant_id_var.set(None)
        _user_id_var.set(None)
        _user_context_var.set(None)


def get_tenant_id() -> Optional[str]:
    """
    Get current tenant ID.

    Returns:
        Tenant ID or None
    """
    return TenantContext.get_tenant_id()


def set_tenant_id(tenant_id: str) -> None:
    """
    Set current tenant ID.

    Args:
        tenant_id: Tenant identifier
    """
    TenantContext.set_tenant_id(tenant_id)


def get_user_id() -> Optional[str]:
    """
    Get current user ID.

    Returns:
        User ID or None
    """
    return TenantContext.get_user_id()


def set_user_id(user_id: str) -> None:
    """
    Set current user ID.

    Args:
        user_id: User identifier
    """
    TenantContext.set_user_id(user_id)


def clear_tenant_context() -> None:
    """Clear all tenant context."""
    TenantContext.clear_context()
