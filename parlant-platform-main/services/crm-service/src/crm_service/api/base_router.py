# pylint: disable=invalid-name, too-many-positional-arguments
"""Base router class for common API endpoint patterns."""

from typing import Any, Callable, Generic, Optional, Type, TypeVar
from uuid import UUID

from crm_service.config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from crm_service.schemas import PaginatedResponse
from crm_service.services.base_service import BaseService
from crm_service.utils.pagination import PaginationHelper
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as fastapi_status
from parlant_platform_common.database import get_tenant_session_dep
from parlant_platform_common.multi_tenancy import get_tenant_id
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

RequestSchema = TypeVar("RequestSchema", bound=BaseModel)
ResponseSchema = TypeVar("ResponseSchema", bound=BaseModel)
ServiceType = TypeVar("ServiceType", bound=BaseService)
ModelType = TypeVar("ModelType")


class BaseRouter(Generic[ModelType, ServiceType, RequestSchema, ResponseSchema]):
    """
    Base class for CRUD API routers.

    Provides common endpoint implementations to reduce code duplication.
    Subclasses should provide model, service, and schema classes.
    """

    def __init__(
        self,
        router: APIRouter,
        service_class: Type[ServiceType],
        model_class: Type[ModelType],
        response_schema: Type[ResponseSchema],
    ) -> None:
        """
        Initialize base router.

        Args:
            router: FastAPI APIRouter instance
            service_class: Service class to use
            model_class: SQLAlchemy model class
            response_schema: Response Pydantic model
        """
        self.router = router
        self.service_class = service_class
        self.model_class = model_class
        self.response_schema = response_schema

    async def create(
        self,
        request: RequestSchema,
        create_handler: Callable[[ServiceType, RequestSchema], Any],
        tenant_id: str = Depends(get_tenant_id),
        session: AsyncSession = Depends(get_tenant_session_dep),
    ) -> ResponseSchema:
        """
        Generic create endpoint handler.

        Args:
            request: Request schema
            create_handler: Callable that creates the entity
            tenant_id: Current tenant ID
            session: Database session

        Returns:
            Response schema
        """
        service = self.service_class(session, tenant_id)
        entity = await create_handler(service, request)
        return self.response_schema.model_validate(entity)

    async def get_by_id(
        self,
        entity_id: UUID,
        tenant_id: str = Depends(get_tenant_id),
        session: AsyncSession = Depends(get_tenant_session_dep),
    ) -> ResponseSchema:
        """
        Generic get by ID endpoint handler.

        Args:
            entity_id: Entity ID
            tenant_id: Current tenant ID
            session: Database session

        Returns:
            Response schema

        Raises:
            HTTPException: If entity not found
        """
        service = self.service_class(session, tenant_id)
        entity = await service.get_by_id(self.model_class, entity_id)
        if not entity:
            raise HTTPException(
                status_code=fastapi_status.HTTP_404_NOT_FOUND,
                detail=f"{self.model_class.__name__} {entity_id} not found",
            )
        return self.response_schema.model_validate(entity)

    async def list_items(
        self,
        page: int = Query(1, ge=1),
        page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
        list_handler: Optional[Callable[[ServiceType, int, int], Any]] = None,
        tenant_id: str = Depends(get_tenant_id),
        session: AsyncSession = Depends(get_tenant_session_dep),
    ) -> PaginatedResponse:
        """
        Generic list endpoint handler.

        Args:
            page: Page number
            page_size: Items per page
            list_handler: Callable that returns (items, total)
            tenant_id: Current tenant ID
            session: Database session

        Returns:
            Paginated response

        Raises:
            ValueError: If list_handler not provided
        """
        if not list_handler:
            raise ValueError("list_handler must be provided")

        service = self.service_class(session, tenant_id)
        items, total = await list_handler(service, page, page_size)

        response_items = [self.response_schema.model_validate(item) for item in items]
        return PaginationHelper.create_paginated_response(
            response_items, page, page_size, total
        )

    async def update_item(
        self,
        entity_id: UUID,
        request: RequestSchema,
        update_handler: Callable[[ServiceType, UUID, RequestSchema], Any],
        tenant_id: str = Depends(get_tenant_id),
        session: AsyncSession = Depends(get_tenant_session_dep),
    ) -> ResponseSchema:
        """
        Generic update endpoint handler.

        Args:
            entity_id: Entity ID
            request: Request schema
            update_handler: Callable that updates the entity
            tenant_id: Current tenant ID
            session: Database session

        Returns:
            Response schema

        Raises:
            HTTPException: If entity not found
        """
        service = self.service_class(session, tenant_id)
        entity = await update_handler(service, entity_id, request)
        if not entity:
            raise HTTPException(
                status_code=fastapi_status.HTTP_404_NOT_FOUND,
                detail=f"{self.model_class.__name__} {entity_id} not found",
            )
        return self.response_schema.model_validate(entity)

    async def delete_item(
        self,
        entity_id: UUID,
        delete_handler: Optional[Callable[[ServiceType, UUID], Any]] = None,
        tenant_id: str = Depends(get_tenant_id),
        session: AsyncSession = Depends(get_tenant_session_dep),
    ) -> None:
        """
        Generic delete endpoint handler.

        Args:
            entity_id: Entity ID
            delete_handler: Callable that deletes the entity (optional)
            tenant_id: Current tenant ID
            session: Database session

        Raises:
            HTTPException: If entity not found or cannot be deleted
        """
        service = self.service_class(session, tenant_id)

        if delete_handler:
            success = await delete_handler(service, entity_id)
        else:
            success = await service.soft_delete(self.model_class, entity_id)

        if not success:
            raise HTTPException(
                status_code=fastapi_status.HTTP_404_NOT_FOUND,
                detail=f"{self.model_class.__name__} {entity_id} not found",
            )
