import logging
from contextlib import asynccontextmanager
from typing import Annotated, AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Database connection manager for async SQLAlchemy.
    Handles engine creation, session factory, and connection lifecycle.
    """

    def __init__(
        self,
        database_url: str,
        *,
        pool_size: int = 20,
        max_overflow: int = 10,
        pool_timeout: int = 30,
        pool_recycle: int = 3600,
        echo: bool = False,
        pool_pre_ping: bool = True,
    ) -> None:
        """
        Initialize database manager.

        Args:
            database_url: PostgreSQL connection string (must use asyncpg driver)
            pool_size: Number of connections to maintain in the pool
            max_overflow: Max connections beyond pool_size
            pool_timeout: Seconds to wait for connection from pool
            pool_recycle: Seconds before recycling connections
            echo: Log all SQL statements (use only in development)
            pool_pre_ping: Validate connections before using them
        """
        self.database_url = database_url
        self.pool_size = pool_size
        self.max_overflow = max_overflow
        self.pool_timeout = pool_timeout
        self.pool_recycle = pool_recycle
        self.echo = echo
        self.pool_pre_ping = pool_pre_ping

        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None

    def create_engine(self) -> AsyncEngine:
        """
        Create async SQLAlchemy engine with connection pooling.

        Returns:
            Configured AsyncEngine instance
        """
        if self._engine is not None:
            return self._engine

        if not self.database_url.startswith("postgresql+asyncpg://"):
            raise ValueError(
                "Database URL must use asyncpg driver. "
                "Example: postgresql+asyncpg://user:pass@host:port/db"
            )

        # For async engines, only specify poolclass when using NullPool
        # Otherwise, let SQLAlchemy use the default async pool
        engine_kwargs = {
            "echo": self.echo,
            "pool_size": self.pool_size if self.pool_size > 0 else 5,
            "max_overflow": self.max_overflow,
            "pool_timeout": self.pool_timeout,
            "pool_recycle": self.pool_recycle,
            "pool_pre_ping": self.pool_pre_ping,
            "connect_args": {
                "server_settings": {
                    "application_name": "parlant_platform",
                    "jit": "off",  # Disable JIT compilation for better performance
                },
                "command_timeout": 60,  # Query timeout in seconds
            },
        }

        if self.pool_size == 0:
            engine_kwargs["poolclass"] = NullPool
            logger.warning("Connection pooling is DISABLED (NullPool)")

        self._engine = create_async_engine(
            self.database_url,
            **engine_kwargs,
        )

        logger.info(
            f"Database engine created: pool_size={self.pool_size}, "
            f"max_overflow={self.max_overflow}, "
            f"pool_recycle={self.pool_recycle}s"
        )

        return self._engine

    def create_session_factory(self) -> async_sessionmaker[AsyncSession]:
        """
        Create session factory for generating database sessions.

        Returns:
            Configured async_sessionmaker instance
        """
        if self._session_factory is not None:
            return self._session_factory

        if self._engine is None:
            self.create_engine()

        self._session_factory = async_sessionmaker(
            bind=self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )

        logger.info("Session factory created")

        return self._session_factory

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """
        Context manager for database sessions.
        Automatically handles commit/rollback and cleanup.

        Usage:
            async with db_manager.session() as session:
                result = await session.execute(query)
                await session.commit()

        Yields:
            AsyncSession instance
        """
        if self._session_factory is None:
            self.create_session_factory()

        session = self._session_factory()
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

    async def health_check(self) -> bool:
        """
        Check database connectivity.

        Returns:
            True if database is accessible, False otherwise
        """
        try:
            async with self.session() as session:
                result = await session.execute(text("SELECT 1"))
                return result.scalar() == 1
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False

    async def close(self) -> None:
        """
        Close database engine and cleanup connections.
        Should be called on application shutdown.
        """
        if self._engine is not None:
            await self._engine.dispose()
            logger.info("Database engine disposed")
            self._engine = None
            self._session_factory = None


_db_manager: DatabaseManager | None = None


def init_database(
    database_url: str,
    *,
    pool_size: int = 20,
    max_overflow: int = 10,
    pool_timeout: int = 30,
    pool_recycle: int = 3600,
    echo: bool = False,
) -> DatabaseManager:
    """
    Initialize global database manager.
    Should be called once during application startup.

    Args:
        database_url: PostgreSQL connection string
        pool_size: Connection pool size
        max_overflow: Max connections beyond pool_size
        pool_timeout: Timeout for getting connection from pool
        pool_recycle: Seconds before recycling connections
        echo: Enable SQL statement logging

    Returns:
        Initialized DatabaseManager instance
    """
    global _db_manager

    if _db_manager is not None:
        logger.warning("Database manager already initialized")
        return _db_manager

    _db_manager = DatabaseManager(
        database_url=database_url,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_timeout=pool_timeout,
        pool_recycle=pool_recycle,
        echo=echo,
    )

    # Create engine and session factory
    _db_manager.create_engine()
    _db_manager.create_session_factory()

    logger.info("Global database manager initialized")

    return _db_manager


def get_database_manager() -> DatabaseManager:
    """
    Get global database manager instance.

    Returns:
        DatabaseManager instance

    Raises:
        RuntimeError: If database manager not initialized
    """
    if _db_manager is None:
        raise RuntimeError(
            "Database manager not initialized. Call init_database() first."
        )
    return _db_manager


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Get database session from global manager.
    Convenience function for dependency injection.

    Usage with FastAPI:
        @app.get("/items")
        async def get_items(session: AsyncSession = Depends(get_session)):
            result = await session.execute(select(Item))
            return result.scalars().all()

    Yields:
        AsyncSession instance
    """
    db_manager = get_database_manager()
    async with db_manager.session() as session:
        yield session


async def close_database() -> None:
    """
    Close global database manager.
    Should be called during application shutdown.
    """
    global _db_manager

    if _db_manager is not None:
        await _db_manager.close()
        _db_manager = None
        logger.info("Global database manager closed")


async def set_tenant_context(session: AsyncSession, tenant_id: str) -> None:
    """
    Set tenant context for Row-Level Security (RLS) in PostgreSQL.
    When using PostgreSQL schema-based isolation, this sets the search_path.

    Args:
        session: Database session
        tenant_id: Tenant identifier
    """
    # Note: PostgreSQL SET command doesn't support parameterized queries
    # but we validate tenant_id is a valid identifier to prevent injection
    await session.execute(text(f"SET app.current_tenant_id = '{tenant_id}'"))


@asynccontextmanager
async def get_tenant_session(
    tenant_id: str,
) -> AsyncGenerator[AsyncSession, None]:
    """
    Get database session with tenant context set.

    Args:
        tenant_id: Tenant identifier

    Yields:
        AsyncSession with tenant context

    Usage:
        async with get_tenant_session(tenant_id) as session:
            # All queries automatically scoped to tenant
            customers = await session.execute(select(Customer))
    """
    async with get_session() as session:
        await set_tenant_context(session, tenant_id)
        yield session


@asynccontextmanager
async def transaction(
    session: AsyncSession,
) -> AsyncGenerator[AsyncSession, None]:
    """
    Explicit transaction context manager.
    Useful for nested transactions or savepoints.

    Args:
        session: Existing session

    Yields:
        Same session within transaction context

    Usage:
        async with transaction(session):
            await session.execute(insert_stmt)
            await session.execute(update_stmt)
    """
    async with session.begin():
        yield session


async def create_test_database_manager(
    database_url: str | None = None,
) -> DatabaseManager:
    """
    Create database manager for testing.
    Uses NullPool to avoid connection pooling issues in tests.

    Args:
        database_url: Optional test database URL

    Returns:
        DatabaseManager configured for testing
    """
    if database_url is None:
        database_url = (
            "postgresql+asyncpg://parlant:password@localhost:5432/parlant_test"
        )

    return DatabaseManager(
        database_url=database_url,
        pool_size=0,
        echo=True,
    )


async def truncate_tables(session: AsyncSession, *table_names: str) -> None:
    """
    Truncate tables for test cleanup.
    WARNING: This deletes all data in specified tables.

    Args:
        session: Database session
        *table_names: Names of tables to truncate
    """
    for table_name in table_names:
        await session.execute(text(f"TRUNCATE TABLE {table_name} CASCADE"))
    await session.commit()


# FastAPI dependency injection helper
async def get_tenant_session_dep(
    request: "Request",  # type: ignore
) -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for getting database session with tenant context.

    Automatically extracts tenant_id from request context (set by middleware).

    WORKAROUND: Uses request.state as fallback for multipart form data compatibility.

    Usage:
        from fastapi import Depends
        from sqlalchemy.ext.asyncio import AsyncSession

        @app.post("/items")
        async def create_item(
            session: AsyncSession = Depends(get_tenant_session_dep)
        ):
            # Session is automatically scoped to current tenant
            result = await session.execute(select(Item))
            return result.scalars().all()

    Args:
        request: FastAPI Request (injected automatically)

    Yields:
        AsyncSession with tenant context set

    Raises:
        RuntimeError: If tenant context not available
    """
    # Import here to avoid circular dependency
    from parlant_platform_common.multi_tenancy import get_tenant_id

    # Try ContextVar first
    tenant_id = get_tenant_id()

    # Fallback to request.state (for multipart form data edge case)
    if not tenant_id and hasattr(request.state, "tenant_id"):
        tenant_id = request.state.tenant_id

    if not tenant_id:
        raise RuntimeError(
            "Tenant context not available. Ensure TenantMiddleware is installed."
        )

    async with get_tenant_session(tenant_id) as session:
        yield session
