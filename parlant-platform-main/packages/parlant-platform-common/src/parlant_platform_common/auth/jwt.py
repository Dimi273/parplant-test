# pylint: disable=too-many-positional-arguments
"""JWT token generation and validation."""

from datetime import datetime, timedelta
from typing import Optional

from jose import JWTError, jwt
from pydantic import BaseModel

from ..config import (
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_ALGORITHM_DEFAULT,
    JWT_REFRESH_TOKEN_EXPIRE_DAYS,
)


class TokenPayload(BaseModel):
    """JWT token payload structure."""

    sub: str  # Subject (user ID)
    tenant_id: str  # Tenant ID for multi-tenancy
    email: Optional[str] = None
    scopes: list[str] = []  # Permissions/roles
    exp: Optional[datetime] = None  # Expiration time
    iat: Optional[datetime] = None  # Issued at
    type: str = "access"  # Token type: access, refresh


class JWTManager:
    """Manages JWT token operations."""

    def __init__(
        self,
        secret_key: str,
        algorithm: str = JWT_ALGORITHM_DEFAULT,
        access_token_expire_minutes: int = JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
        refresh_token_expire_days: int = JWT_REFRESH_TOKEN_EXPIRE_DAYS,
    ):
        """
        Initialize JWT manager.

        Args:
            secret_key: Secret key for signing tokens
            algorithm: JWT algorithm (HS256, RS256, etc.)
            access_token_expire_minutes: Access token expiration time in minutes
            refresh_token_expire_days: Refresh token expiration time in days
        """
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire_minutes = access_token_expire_minutes
        self.refresh_token_expire_days = refresh_token_expire_days

    def create_access_token(
        self,
        subject: str,
        tenant_id: str,
        email: Optional[str] = None,
        scopes: Optional[list[str]] = None,
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        """
        Create an access token.

        Args:
            subject: User ID or unique identifier
            tenant_id: Tenant ID for multi-tenancy
            email: User email (optional)
            scopes: List of permissions/roles
            expires_delta: Custom expiration time

        Returns:
            Encoded JWT token
        """
        if scopes is None:
            scopes = []

        expire = datetime.utcnow() + (
            expires_delta or timedelta(minutes=self.access_token_expire_minutes)
        )

        to_encode = {
            "sub": subject,
            "tenant_id": tenant_id,
            "email": email,
            "scopes": scopes,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access",
        }

        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt

    def create_refresh_token(
        self,
        subject: str,
        tenant_id: str,
        expires_delta: Optional[timedelta] = None,
    ) -> str:
        """
        Create a refresh token.

        Args:
            subject: User ID
            tenant_id: Tenant ID
            expires_delta: Custom expiration time

        Returns:
            Encoded refresh token
        """
        expire = datetime.utcnow() + (
            expires_delta or timedelta(days=self.refresh_token_expire_days)
        )

        to_encode = {
            "sub": subject,
            "tenant_id": tenant_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "refresh",
        }

        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt

    def verify_token(
        self, token: str, token_type: str = "access"
    ) -> Optional[TokenPayload]:
        """
        Verify and decode a JWT token.

        Args:
            token: JWT token to verify
            token_type: Expected token type (access or refresh)

        Returns:
            TokenPayload if valid, None if invalid

        Raises:
            JWTError: If token is invalid
        """
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])

            # Verify token type
            if payload.get("type") != token_type:
                return None

            token_payload = TokenPayload(**payload)
            return token_payload

        except JWTError:
            return None

    def get_token_payload(self, token: str) -> Optional[TokenPayload]:
        """
        Get payload from token without strict validation.

        Args:
            token: JWT token

        Returns:
            TokenPayload if successfully decoded, None otherwise
        """
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return TokenPayload(**payload)
        except JWTError:
            return None

    def is_token_expired(self, token: str) -> bool:
        """
        Check if a token is expired.

        Args:
            token: JWT token

        Returns:
            True if expired, False if valid
        """
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            exp = payload.get("exp")
            if exp is None:
                return True
            return datetime.fromtimestamp(datetime.timezone.utc).fromtimestamp(
                exp
            ) < datetime.now(datetime.timezone.utc)
        except JWTError:
            return True


def create_token_pair(
    jwt_manager: JWTManager,
    user_id: str,
    tenant_id: str,
    email: Optional[str] = None,
    scopes: Optional[list[str]] = None,
) -> dict[str, str]:
    """
    Create both access and refresh tokens.

    Args:
        jwt_manager: JWTManager instance
        user_id: User ID
        tenant_id: Tenant ID
        email: User email
        scopes: Permissions/roles

    Returns:
        Dictionary with 'access_token' and 'refresh_token'
    """
    access_token = jwt_manager.create_access_token(
        subject=user_id,
        tenant_id=tenant_id,
        email=email,
        scopes=scopes or [],
    )
    refresh_token = jwt_manager.create_refresh_token(
        subject=user_id,
        tenant_id=tenant_id,
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }
