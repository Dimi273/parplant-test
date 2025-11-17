"""Authentication module for JWT tokens and password management."""

from ..auth.dependencies import (
    AuthenticationProvider,
    ScopeDependency,
    ScopesDependency,
)
from .jwt import JWTManager, TokenPayload, create_token_pair
from .password import PasswordManager, hash_password, password_manager, verify_password

__all__ = [
    # JWT
    "JWTManager",
    "TokenPayload",
    "create_token_pair",
    # Password
    "PasswordManager",
    "password_manager",
    "hash_password",
    "verify_password",
    # Authentication Provider
    "AuthenticationProvider",
    "ScopeDependency",
    "ScopesDependency",
]
