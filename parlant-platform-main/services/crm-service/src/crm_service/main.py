"""
CRM Service - Main FastAPI Application.

Multi-tenant customer relationship management service with support for
customers, orders, interactions, tickets, carts, and journey tracking.

Updated: Fixed tenant_id dependency injection to use direct context access.
"""

import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from crm_service.api import (
    carts_router,
    customers_router,
    interactions_router,
    journey_router,
    orders_router,
    policy_documents_router,
    products_router,
    promotions_router,
    tickets_router,
)
from crm_service.config import ALLOWED_ORIGINS, JWT_ALGORITHM, JWT_SECRET_KEY, LOG_LEVEL
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from parlant_platform_common.auth.jwt import JWTManager
from parlant_platform_common.database import (
    close_database,
    get_database_manager,
    init_database,
)
from parlant_platform_common.monitoring import LogLevel, StructuredLogger
from parlant_platform_common.multi_tenancy import (
    TenantHeaderMiddleware,
    TenantMiddleware,
)

logger = StructuredLogger(__name__, LogLevel[LOG_LEVEL])


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan context manager.
    Handles startup and shutdown events.

    Args:
        _: FastAPI application instance (unused, required by lifespan signature)

    Yields:
        None during application runtime
    """
    # Startup
    logger.info("CRM Service starting up...")

    # Initialize database
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://parlant:password@localhost:5432/parlant_platform",
    )
    db_manager = init_database(
        database_url=database_url,
        pool_size=20,
        max_overflow=10,
        pool_timeout=30,
        pool_recycle=3600,
        echo=(LOG_LEVEL == "debug"),
    )
    logger.info("Database initialized")

    # Health check
    health = await db_manager.health_check()
    if not health:
        logger.warning("Database health check failed - proceeding anyway")
    else:
        logger.info("Database health check passed")

    yield

    # Shutdown
    logger.info("CRM Service shutting down...")
    await close_database()
    logger.info("Database connections closed")


def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.

    Returns:
        Configured FastAPI application instance
    """
    fast_api_app = FastAPI(
        title="CRM Service",
        description="Multi-tenant customer relationship management service",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Add middleware
    # Initialize JWT manager for tenant middleware
    jwt_manager = JWTManager(
        secret_key=JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )

    # Tenant context middleware for JWT authentication
    fast_api_app.add_middleware(TenantMiddleware, jwt_manager=jwt_manager)

    # CORS middleware
    fast_api_app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Health check endpoint
    @fast_api_app.get("/health")
    async def health_check() -> dict[str, str]:
        """
        Health check endpoint for load balancers.

        Returns:
            Health status dictionary
        """
        db_manager = get_database_manager()
        db_health = await db_manager.health_check()

        status = "healthy" if db_health else "unhealthy"
        return {
            "status": status,
            "service": "crm-service",
            "version": "0.1.0",
        }

    # Root endpoint
    @fast_api_app.get("/")
    async def root() -> dict[str, str]:
        """
        Root endpoint returning service information.

        Returns:
            Service information dictionary
        """
        return {
            "service": "CRM Service",
            "version": "0.1.0",
            "docs": "http://localhost:8003/docs",
        }

    # Debug endpoint to test tenant context
    @fast_api_app.get("/debug/tenant")
    async def debug_tenant() -> dict[str, str | None]:
        """Debug endpoint to check tenant context."""
        from parlant_platform_common.multi_tenancy import get_tenant_id as get_tid
        tenant_from_context = get_tid()
        return {
            "tenant_id": tenant_from_context,
            "message": "Tenant context check"
        }

    # Include routers
    fast_api_app.include_router(customers_router)
    fast_api_app.include_router(products_router)
    fast_api_app.include_router(promotions_router)
    fast_api_app.include_router(orders_router)
    fast_api_app.include_router(interactions_router)
    fast_api_app.include_router(tickets_router)
    fast_api_app.include_router(carts_router)
    fast_api_app.include_router(journey_router)
    fast_api_app.include_router(policy_documents_router)

    logger.info("FastAPI application created with all routers registered")

    return fast_api_app


app = create_app()
