# pylint: disable=too-many-positional-arguments, not-callable
"""Query builder utility for common database patterns."""

from typing import Any

from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession


class ListQueryBuilder:
    """Helper class for building common list queries."""

    @staticmethod
    async def execute_paginated_query(
        session: AsyncSession,
        model: Any,
        filters: list[Any],
        page: int = 1,
        page_size: int = 20,
        order_by_column: Any = None,
    ) -> tuple[list[Any], int]:
        """
        Execute a paginated query.

        Args:
            session: Database session
            model: SQLAlchemy model class
            filters: List of filter conditions
            page: Page number (1-indexed)
            page_size: Items per page
            order_by_column: Column to order by (defaults to created_at DESC)

        Returns:
            Tuple of (results, total count)
        """
        # Default ordering
        if order_by_column is None:
            order_by_column = desc(model.created_at)

        # Count total
        count_query = select(func.count(model.id)).where(and_(*filters))
        count_result = await session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(model)
            .where(and_(*filters))
            .order_by(order_by_column)
            .offset(offset)
            .limit(page_size)
        )

        result = await session.execute(query)
        items = result.scalars().all()

        return items, total
