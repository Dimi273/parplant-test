# pylint: disable=duplicate-code
"""FastAPI dependency injection for authentication."""

from typing import Optional

from fastapi import HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..auth.jwt import JWTManager, TokenPayload


class AuthenticationProvider:
    """Manages authentication dependencies for FastAPI applications."""

    def __init__(self, jwt_manager: JWTManager):
        """
        Initialize authentication provider.

        Args:
            jwt_manager: JWTManager instance for token operations
        """
        self.jwt_manager = jwt_manager
        self.security_scheme = HTTPBearer()

    def verify_credentials(self, credentials: HTTPAuthorizationCredentials) -> str:
        """
        Extract and validate token from credentials.

        Args:
            credentials: HTTP Authorization credentials

        Returns:
            Valid JWT token string

        Raises:
            HTTPException: If token is missing or invalid
        """
        if not credentials or not credentials.credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing authentication token",
            )
        return credentials.credentials

    def get_user_from_token(self, token: str) -> TokenPayload:
        """
        Verify token and extract user payload.

        Args:
            token: JWT token string

        Returns:
            TokenPayload with user and tenant info

        Raises:
            HTTPException: If token is invalid or expired
        """
        payload = self.jwt_manager.verify_token(token, token_type="access")

        if payload is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
            )

        return payload

    def validate_scope(self, current_user: TokenPayload, scope: str) -> None:
        """
        Verify user has required scope.

        Args:
            current_user: User token payload
            scope: Required permission scope

        Raises:
            HTTPException: If user lacks required scope
        """
        if scope not in (current_user.scopes or []):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required scope: {scope}",
            )

    def validate_any_scope(self, current_user: TokenPayload, scopes: list[str]) -> None:
        """
        Verify user has any of the required scopes.

        Args:
            current_user: User token payload
            scopes: List of acceptable permission scopes

        Raises:
            HTTPException: If user lacks all required scopes
        """
        user_scopes = set(current_user.scopes or [])
        required = set(scopes)

        if not required.intersection(user_scopes):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required one of: {scopes}",
            )

    def validate_all_scopes(
        self, current_user: TokenPayload, scopes: list[str]
    ) -> None:
        """
        Verify user has all required scopes.

        Args:
            current_user: User token payload
            scopes: List of required permission scopes

        Raises:
            HTTPException: If user lacks any required scope
        """
        user_scopes = set(current_user.scopes or [])
        required = set(scopes)

        if not required.issubset(user_scopes):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required all of: {scopes}",
            )

    def extract_user_id(self, current_user: TokenPayload) -> str:
        """Extract user ID from token payload."""
        return current_user.sub

    def extract_tenant_id(self, current_user: TokenPayload) -> str:
        """Extract tenant ID from token payload."""
        return current_user.tenant_id

    def extract_email(self, current_user: TokenPayload) -> Optional[str]:
        """Extract email from token payload."""
        return current_user.email

    def extract_scopes(self, current_user: TokenPayload) -> list[str]:
        """Extract scopes from token payload."""
        return current_user.scopes or []


class ScopeDependency:
    """Represents a specific scope requirement for dependency injection."""

    def __init__(self, auth_provider: AuthenticationProvider, required_scope: str):
        """
        Initialize scope dependency.

        Args:
            auth_provider: AuthenticationProvider instance
            required_scope: Required permission scope
        """
        self.auth_provider = auth_provider
        self.required_scope = required_scope

    async def __call__(self, current_user: TokenPayload) -> TokenPayload:
        """
        Validate user has required scope.

        Args:
            current_user: User token payload

        Returns:
            TokenPayload if authorized

        Raises:
            HTTPException: If user lacks required scope
        """
        self.auth_provider.validate_scope(current_user, self.required_scope)
        return current_user


class ScopesDependency:
    """Represents multiple scope requirements for dependency injection."""

    def __init__(
        self,
        auth_provider: AuthenticationProvider,
        required_scopes: list[str],
        require_all: bool = False,
    ):
        """
        Initialize scopes dependency.

        Args:
            auth_provider: AuthenticationProvider instance
            required_scopes: List of required permission scopes
            require_all: If True, all scopes required; if False, any scope sufficient
        """
        self.auth_provider = auth_provider
        self.required_scopes = required_scopes
        self.require_all = require_all

    async def __call__(self, current_user: TokenPayload) -> TokenPayload:
        """
        Validate user has required scopes.

        Args:
            current_user: User token payload

        Returns:
            TokenPayload if authorized

        Raises:
            HTTPException: If user lacks required scopes
        """
        if self.require_all:
            self.auth_provider.validate_all_scopes(current_user, self.required_scopes)
        else:
            self.auth_provider.validate_any_scope(current_user, self.required_scopes)
        return current_user
