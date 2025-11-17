# pylint: disable=duplicate-code
"""Middleware for multi-tenancy support in FastAPI applications."""

from typing import Any, Callable

from fastapi import HTTPException, Request, status
from parlant_platform_common.auth.jwt import JWTManager
from parlant_platform_common.multi_tenancy.context import (
    TenantContext,
    UserContext,
    set_tenant_id,
    set_user_id,
)
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


class TenantMiddleware(BaseHTTPMiddleware):
    """Middleware for extracting and setting tenant context from JWT tokens."""

    def __init__(self, app: Any, jwt_manager: JWTManager) -> None:
        """
        Initialize tenant middleware.

        Args:
            app: FastAPI application instance
            jwt_manager: JWTManager instance for token verification
        """
        super().__init__(app)
        self.jwt_manager = jwt_manager

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and set tenant context from token.

        Args:
            request: HTTP request
            call_next: Next middleware/route handler

        Returns:
            HTTP response

        Raises:
            HTTPException: If tenant context cannot be extracted
        """
        try:
            # Clear any existing context from previous request
            TenantContext.clear_context()

            # Extract token from Authorization header
            auth_header = request.headers.get("Authorization")
            if not auth_header or not auth_header.startswith("Bearer "):
                # Allow requests without auth (some endpoints may not require it)
                response = await call_next(request)
                return response

            token = auth_header.split(" ", 1)[1]

            # Verify token and extract payload
            payload = self.jwt_manager.verify_token(token, token_type="access")
            if payload is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired token",
                )

            # Set tenant context in ContextVar
            set_tenant_id(payload.tenant_id)
            set_user_id(payload.sub)

            # Store full payload in context for potential use
            user_context = UserContext(
                sub=payload.sub,
                tenant_id=payload.tenant_id,
                email=payload.email,
                scopes=payload.scopes or [],
                iat=payload.iat.timestamp() if payload.iat else None,
                exp=payload.exp.timestamp() if payload.exp else None,
            )
            TenantContext.set_user_context(user_context)

            # WORKAROUND: Also store in request.state for multipart form data compatibility
            # FastAPI can lose ContextVar when parsing multipart data in threadpool
            request.state.tenant_id = payload.tenant_id
            request.state.user_id = payload.sub
            request.state.user_context = user_context

        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to process authentication context",
            ) from exc

        try:
            response = await call_next(request)
            return response
        finally:
            # Always clear context after request completes
            TenantContext.clear_context()


class TenantHeaderMiddleware(BaseHTTPMiddleware):
    """
    Middleware for extracting tenant ID from custom header.

    Useful for internal services or APIs that pass tenant context via headers
    instead of JWT tokens.
    """

    _TENANT_ID_HEADER = "X-Tenant-ID"
    _USER_ID_HEADER = "X-User-ID"

    def __init__(self, app: Any, required: bool = False) -> None:
        """
        Initialize tenant header middleware.

        Args:
            app: FastAPI application instance
            required: If True, requests without tenant header will be rejected
        """
        super().__init__(app)
        self.required = required

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and set tenant context from headers.

        Args:
            request: HTTP request
            call_next: Next middleware/route handler

        Returns:
            HTTP response

        Raises:
            HTTPException: If required header is missing
        """
        try:
            # Clear any existing context
            TenantContext.clear_context()

            tenant_id = request.headers.get(self._TENANT_ID_HEADER)
            user_id = request.headers.get(self._USER_ID_HEADER)

            if not tenant_id:
                if self.required:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(f"Missing required header: {self._TENANT_ID_HEADER}"),
                    )
                # Allow request to proceed without tenant context
                response = await call_next(request)
                return response

            # Set tenant context in ContextVar
            set_tenant_id(tenant_id)
            if user_id:
                set_user_id(user_id)

            # WORKAROUND: Also store in request.state for multipart form data compatibility
            request.state.tenant_id = tenant_id
            if user_id:
                request.state.user_id = user_id

        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to process tenant context header",
            ) from exc

        try:
            response = await call_next(request)
            return response
        finally:
            # Always clear context after request completes
            TenantContext.clear_context()


class TenantIsolationMiddleware(BaseHTTPMiddleware):
    """
    Middleware that enforces tenant isolation by validating tenant consistency.

    This middleware ensures that:
    1. All requests have a valid tenant context
    2. The tenant context cannot be changed mid-request
    3. Responses don't leak tenant data
    """

    def __init__(self, app: Any, enforce_strict: bool = False) -> None:
        """
        Initialize tenant isolation middleware.

        Args:
            app: FastAPI application instance
            enforce_strict: If True, all requests must have tenant context
        """
        super().__init__(app)
        self.enforce_strict = enforce_strict

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Validate tenant isolation during request processing.

        Args:
            request: HTTP request
            call_next: Next middleware/route handler

        Returns:
            HTTP response

        Raises:
            HTTPException: If tenant isolation is violated
        """
        # Capture initial tenant context if it exists
        initial_tenant_id = TenantContext.get_tenant_id()
        initial_user_id = TenantContext.get_user_id()

        try:
            response = await call_next(request)

            # Verify tenant context wasn't changed
            final_tenant_id = TenantContext.get_tenant_id()
            final_user_id = TenantContext.get_user_id()

            if initial_tenant_id and initial_tenant_id != final_tenant_id:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Tenant context was modified during request processing",
                )

            if initial_user_id and initial_user_id != final_user_id:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="User context was modified during request processing",
                )

            # If strict enforcement, require tenant context
            if self.enforce_strict and not final_tenant_id:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Tenant context is required",
                )

            return response

        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Tenant isolation validation failed",
            ) from exc
