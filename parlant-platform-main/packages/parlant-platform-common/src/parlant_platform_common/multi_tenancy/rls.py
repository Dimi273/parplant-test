# pylint: disable=not-callable
"""Row-level security (RLS) filters for multi-tenant data isolation."""

from typing import Any, Optional, Type, TypeVar

from parlant_platform_common.multi_tenancy.context import TenantContext
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

T = TypeVar("T", bound=DeclarativeBase)


class RLSFilter:
    """Base class for row-level security filters."""

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize RLS filter.

        Args:
            session: SQLAlchemy async session
        """
        self.session = session
        self.tenant_id = TenantContext.get_tenant_id()

    def _validate_tenant_context(self) -> None:
        """
        Validate that tenant context is available.

        Raises:
            ValueError: If tenant context is not set
        """
        if not self.tenant_id:
            raise ValueError(
                "Tenant context is not set. "
                "Ensure TenantContext.set_tenant_id() is called before accessing data."
            )


class TenantRLSFilter(RLSFilter):
    """Row-level security filter for tenant-scoped data models."""

    async def get_by_id(self, model: Type[T], record_id: str) -> Optional[T]:
        """
        Retrieve a record by ID with tenant isolation.

        Args:
            model: SQLAlchemy model class
            record_id: Record ID to retrieve

        Returns:
            Model instance if found and belongs to current tenant, None otherwise
        """
        self._validate_tenant_context()

        # Query with tenant isolation
        query = select(model).where(
            and_(
                model.id == record_id,
                model.tenant_id == self.tenant_id,
            )
        )

        result = await self.session.execute(query)
        return result.scalars().first()

    def get_tenant_filter(self, model: Type[T]) -> Any:
        """
        Get SQLAlchemy filter for tenant isolation.

        Args:
            model: SQLAlchemy model class

        Returns:
            SQLAlchemy filter clause
        """
        self._validate_tenant_context()
        return model.tenant_id == self.tenant_id

    async def get_all(
        self,
        model: Type[T],
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> list[T]:
        """
        Retrieve all records for current tenant with optional pagination.

        Args:
            model: SQLAlchemy model class
            limit: Maximum records to return
            offset: Number of records to skip

        Returns:
            List of model instances
        """
        self._validate_tenant_context()

        query = select(model).where(self.get_tenant_filter(model))

        if limit:
            query = query.limit(limit)
        if offset:
            query = query.offset(offset)

        result = await self.session.execute(query)
        return result.scalars().all()

    async def count(self, model: Type[T]) -> int:
        """
        Count records for current tenant.

        Args:
            model: SQLAlchemy model class

        Returns:
            Number of records
        """
        self._validate_tenant_context()

        query = (
            select(func.count()).select_from(model).where(self.get_tenant_filter(model))
        )
        result = await self.session.execute(query)
        return result.scalar() or 0


class SoftDeleteRLSFilter(TenantRLSFilter):
    """Row-level security filter for soft-deleted tenant-scoped data."""

    async def get_by_id(
        self,
        model: Type[T],
        record_id: str,
        include_deleted: bool = False,
    ) -> Optional[T]:
        """
        Retrieve a record by ID with tenant isolation and soft-delete filtering.

        Args:
            model: SQLAlchemy model class
            record_id: Record ID to retrieve
            include_deleted: If True, include soft-deleted records

        Returns:
            Model instance if found and belongs to current tenant, None otherwise
        """
        self._validate_tenant_context()

        filters = [
            model.id == record_id,
            model.tenant_id == self.tenant_id,
        ]

        # Only include non-deleted records unless specified
        if not include_deleted and hasattr(model, "deleted_at"):
            filters.append(model.deleted_at.is_(None))

        query = select(model).where(and_(*filters))
        result = await self.session.execute(query)
        return result.scalars().first()

    async def get_all(
        self,
        model: Type[T],
        limit: Optional[int] = None,
        offset: int = 0,
        include_deleted: bool = False,
    ) -> list[T]:
        """
        Retrieve all records for current tenant with soft-delete filtering.

        Args:
            model: SQLAlchemy model class
            limit: Maximum records to return
            offset: Number of records to skip
            include_deleted: If True, include soft-deleted records

        Returns:
            List of model instances
        """
        self._validate_tenant_context()

        filters = [self.get_tenant_filter(model)]

        if not include_deleted and hasattr(model, "deleted_at"):
            filters.append(model.deleted_at.is_(None))

        query = select(model).where(and_(*filters))

        if limit:
            query = query.limit(limit)
        if offset:
            query = query.offset(offset)

        result = await self.session.execute(query)
        return result.scalars().all()

    async def count(self, model: Type[T], include_deleted: bool = False) -> int:
        """
        Count records for current tenant with soft-delete filtering.

        Args:
            model: SQLAlchemy model class
            include_deleted: If True, include soft-deleted records

        Returns:
            Number of records
        """
        self._validate_tenant_context()

        filters = [self.get_tenant_filter(model)]

        if not include_deleted and hasattr(model, "deleted_at"):
            filters.append(model.deleted_at.is_(None))

        query = select(func.count()).select_from(model).where(and_(*filters))
        result = await self.session.execute(query)
        return result.scalar() or 0


class RLSQueryBuilder:
    """Builder for constructing RLS-filtered queries."""

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize query builder.

        Args:
            session: SQLAlchemy async session
        """
        self.session = session
        self.tenant_id = TenantContext.get_tenant_id()
        self.filters: list[Any] = []

    def _validate_tenant_context(self) -> None:
        """
        Validate that tenant context is available.

        Raises:
            ValueError: If tenant context is not set
        """
        if not self.tenant_id:
            raise ValueError(
                "Tenant context is not set. "
                "Ensure TenantContext.set_tenant_id() is called before querying."
            )

    def add_filter(self, filter_clause: Any) -> "RLSQueryBuilder":
        """
        Add a filter clause to the query.

        Args:
            filter_clause: SQLAlchemy filter expression

        Returns:
            Self for method chaining
        """
        self.filters.append(filter_clause)
        return self

    def add_tenant_filter(self, model: Type[T]) -> "RLSQueryBuilder":
        """
        Add tenant isolation filter.

        Args:
            model: SQLAlchemy model class

        Returns:
            Self for method chaining
        """
        self._validate_tenant_context()
        self.filters.append(model.tenant_id == self.tenant_id)
        return self

    def add_active_filter(self, model: Type[T]) -> "RLSQueryBuilder":
        """
        Add soft-delete filter (only non-deleted records).

        Args:
            model: SQLAlchemy model class

        Returns:
            Self for method chaining
        """
        if hasattr(model, "deleted_at"):
            self.filters.append(model.deleted_at.is_(None))
        return self

    async def execute(self, query: Any) -> Any:
        """
        Execute a query with all filters applied.

        Args:
            query: SQLAlchemy select query

        Returns:
            Query result
        """
        # Apply all filters
        if self.filters:
            query = query.where(and_(*self.filters))

        return await self.session.execute(query)

    async def count(self, query: Any) -> int:
        """
        Count results matching the query filters.

        Args:
            query: SQLAlchemy select query

        Returns:
            Number of matching records
        """
        # Reconstruct query as count query
        count_query = select(func.count()).select_from(query.subquery())

        # Apply filters
        if self.filters:
            count_query = count_query.where(and_(*self.filters))

        result = await self.session.execute(count_query)
        return result.scalar() or 0
