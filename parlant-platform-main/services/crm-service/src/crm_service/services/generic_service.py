# pylint: disable=too-many-positional-arguments
"""Generic CRUD service for simple entities."""

from typing import Any, Generic, Optional, Type, TypeVar
from uuid import UUID

from crm_service.services.base_service import BaseService
from sqlalchemy.ext.asyncio import AsyncSession

T = TypeVar("T")


class GenericCRUDService(BaseService, Generic[T]):
    """
    Generic CRUD service for simple entities without custom business logic.

    Provides standard CRUD operations for any SQLAlchemy model.
    Subclass this for entities that need custom logic.
    """

    model_class: Type[T]

    def __init__(self, session: AsyncSession, tenant_id: str) -> None:
        """
        Initialize generic CRUD service.

        Args:
            session: Database session with tenant context
            tenant_id: Current tenant ID
        """
        super().__init__(session, tenant_id)
        if not hasattr(self, "model_class"):
            raise ValueError(f"{self.__class__.__name__} must define model_class")

    async def get_by_id(self, model: type[T], entity_id: UUID) -> Optional[T]:
        # pylint: disable=signature-differs
        """
        Get entity by ID.

        Args:
            entity_id: Entity ID

        Returns:
            Entity or None if not found
        """
        return await super().get_by_id(model, entity_id)

    async def list_all(
        self,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[list[Any]] = None,
    ) -> tuple[list[T], int]:
        """
        List all entities with optional filtering.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            filters: Optional filter conditions

        Returns:
            Tuple of (items, total count)
        """
        filters = filters or []
        return await self.list_with_filters(self.model_class, filters, page, page_size)

    async def create(self, entity: T) -> T:
        """
        Create a new entity.

        Args:
            entity: SQLAlchemy model instance

        Returns:
            Created entity
        """
        entity = await self.save_and_refresh(entity)
        await self.commit()
        self.log_action("CREATE", entity.id)
        return entity

    async def update(self, entity_id: UUID, update_dict: dict[str, Any]) -> Optional[T]:
        """
        Update entity fields.

        Args:
            entity_id: Entity ID
            update_dict: Dictionary of fields to update

        Returns:
            Updated entity or None if not found
        """
        entity = await self.get_by_id(self.model_class, entity_id)
        if not entity:
            return None

        for key, value in update_dict.items():
            if value is not None:
                setattr(entity, key, value)

        entity = await self.save_and_refresh(entity)
        await self.commit()
        self.log_action("UPDATE", entity_id)

        return entity

    async def delete(self, entity_id: UUID) -> bool:
        """
        Delete (soft delete) entity.

        Args:
            entity_id: Entity ID

        Returns:
            True if deleted, False if not found
        """
        return await self.soft_delete(self.model_class, entity_id)  # type: ignore

    async def exists(self, entity_id: UUID) -> bool:
        """
        Check if entity exists.

        Args:
            entity_id: Entity ID

        Returns:
            True if exists, False otherwise
        """
        entity = await self.get_by_id(self.model_class, entity_id)
        return entity is not None
