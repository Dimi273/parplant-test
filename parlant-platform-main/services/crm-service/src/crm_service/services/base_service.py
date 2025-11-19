# pylint: disable=too-many-positional-arguments, not-callable
"""Base service class for all CRM services."""

import logging
from typing import Any, Optional, Type, TypeVar
from uuid import UUID

from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

T = TypeVar("T")  # SQLAlchemy Model
U = TypeVar("U")  # Request/Response Schema


class BaseService:
    """
    Base service class providing common functionality.

    All CRM services should inherit from this class to ensure consistent
    error handling, logging, and multi-tenancy support.
    """

    def __init__(self, session: AsyncSession, tenant_id: str) -> None:
        """
        Initialize base service.

        Args:
            session: Database session with tenant context
            tenant_id: Current tenant ID
        """
        self.session = session
        self.tenant_id = tenant_id
        self.logger = logging.getLogger(self.__class__.__name__)

    async def execute_query(
        self, query: Any, raise_on_empty: bool = False
    ) -> Optional[Any]:
        """
        Execute a database query safely.

        Args:
            query: SQLAlchemy query object
            raise_on_empty: Whether to raise exception if no results

        Returns:
            Query result or None

        Raises:
            Exception: If query execution fails
        """
        try:
            result = await self.session.execute(query)
            data = result.scalars().first()

            if data is None and raise_on_empty:
                self.logger.warning(f"Query returned no results: {query}")
                return None

            return data
        except Exception as e:
            self.logger.error(f"Query execution failed: {e}")
            raise

    async def execute_query_all(self, query: Any) -> list[Any]:
        """
        Execute a database query returning all results.

        Args:
            query: SQLAlchemy query object

        Returns:
            List of query results

        Raises:
            Exception: If query execution fails
        """
        try:
            result = await self.session.execute(query)
            return result.scalars().all()
        except Exception as e:
            self.logger.error(f"Query execution failed: {e}")
            raise

    async def save_and_refresh(self, obj: T) -> T:
        """
        Save object to database and refresh to get updated fields.

        Args:
            obj: SQLAlchemy model instance

        Returns:
            Refreshed object

        Raises:
            Exception: If save/refresh fails
        """
        try:
            self.session.add(obj)
            await self.session.flush()
            await self.session.refresh(obj)
            return obj
        except Exception as e:
            self.logger.error(f"Failed to save and refresh object: {e}")
            raise

    async def commit(self) -> None:
        """
        Commit current transaction.

        Raises:
            Exception: If commit fails
        """
        try:
            await self.session.commit()
        except Exception as e:
            await self.session.rollback()
            self.logger.error(f"Failed to commit transaction: {e}")
            raise

    def log_action(
        self, action: str, entity_id: UUID, details: Optional[str] = None
    ) -> None:
        """
        Log an action for audit trail.

        Args:
            action: Action name (CREATE, UPDATE, DELETE)
            entity_id: Entity ID
            details: Optional additional details
        """
        message = f"{action} {entity_id}"
        if details:
            message = f"{message}: {details}"
        self.logger.info(f"[Tenant: {self.tenant_id}] {message}")

    async def get_by_id(self, model: type[T], entity_id: UUID) -> Optional[T]:
        """
        Generic get by ID with tenant filtering.

        Args:
            model: SQLAlchemy model class
            entity_id: Entity ID

        Returns:
            Entity or None if not found
        """
        return await self.execute_query(
            select(model).where(
                and_(
                    model.id == entity_id,
                    model.tenant_id == UUID(self.tenant_id),
                    model.deleted_at.is_(None),
                )
            )
        )

    async def list_with_filters(
        self,
        model: type[T],
        filters: list[Any],
        page: int = 1,
        page_size: int = 20,
        order_by: Any = None,
    ) -> tuple[list[T], int]:
        """
        Generic paginated list with tenant filtering.

        Args:
            model: SQLAlchemy model class
            filters: List of filter conditions
            page: Page number (1-indexed)
            page_size: Items per page
            order_by: Order by clause (defaults to created_at DESC)

        Returns:
            Tuple of (items, total count)
        """
        # Default ordering
        if order_by is None:
            order_by = desc(model.created_at)

        # Add tenant and soft delete filters
        all_filters = filters + [
            model.tenant_id == UUID(self.tenant_id),
            model.deleted_at.is_(None),
        ]

        # Count total
        count_query = select(func.count(model.id)).where(and_(*all_filters))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(model)
            .where(and_(*all_filters))
            .order_by(order_by)
            .offset(offset)
            .limit(page_size)
        )

        items = await self.execute_query_all(query)
        return items, total

    async def soft_delete(self, model: type[T], entity_id: UUID) -> bool:
        """
        Generic soft delete.

        Args:
            model: SQLAlchemy model class
            entity_id: Entity ID

        Returns:
            True if deleted, False if not found
        """
        entity = await self.get_by_id(model, entity_id)
        if not entity:
            return False

        entity.deleted_at = func.now()
        await self.save_and_refresh(entity)
        await self.commit()
        self.log_action("DELETE", entity_id)

        return True

    async def soft_delete_related(
        self,
        model: Type[T],
        filters: list,
        batch_size: int = 100
    ) -> int:
        """
        Soft delete related entities in batches.

        Args:
            model: SQLAlchemy model class
            filters: List of filter conditions
            batch_size: Number of records to process per batch

        Returns:
            Number of entities deleted

        Example:
            await self.soft_delete_related(
                PolicyDocumentChunk,
                [
                    PolicyDocumentChunk.policy_document_id == doc_id,
                    PolicyDocumentChunk.tenant_id == self.tenant_id,
                    PolicyDocumentChunk.deleted_at.is_(None),
                ]
            )
        """
        query = select(model).where(and_(*filters))
        entities = await self.execute_query_all(query)

        deleted_count = 0
        for i in range(0, len(entities), batch_size):
            batch = entities[i:i+batch_size]
            for entity in batch:
                entity.deleted_at = func.now()

            await self.session.flush()
            deleted_count += len(batch)

            self.logger.info(
                f"Soft deleted {len(batch)} {model.__name__} records "
                f"(batch {i // batch_size + 1})"
            )

        await self.session.commit()
        return deleted_count
