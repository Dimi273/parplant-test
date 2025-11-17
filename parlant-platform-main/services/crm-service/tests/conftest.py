"""Pytest configuration and fixtures for CRM service tests."""

import asyncio
from typing import AsyncGenerator
from uuid import uuid4

import pytest
from parlant_platform_common.database.base import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool


@pytest.fixture(scope="session")
def event_loop() -> asyncio.AbstractEventLoop:
    """
    Create an instance of the default event loop for each test session.

    Yields:
        Event loop instance
    """
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def test_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Create a test database session.

    Uses SQLite with in-memory database for fast test execution.

    Yields:
        Database session
    """
    # Create in-memory SQLite engine
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # Create tables
    async with engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.create_all)

    async_session = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session() as session:
        yield session

    await engine.dispose()


@pytest.fixture
def test_tenant_id() -> str:
    """
    Get a test tenant ID.

    Returns:
        Test tenant UUID string
    """
    return str(uuid4())


@pytest.fixture
def test_user_id() -> str:
    """
    Get a test user ID.

    Returns:
        Test user UUID string
    """
    return str(uuid4())


@pytest.fixture
def test_customer_id() -> str:
    """
    Get a test customer ID.

    Returns:
        Test customer UUID string
    """
    return str(uuid4())
