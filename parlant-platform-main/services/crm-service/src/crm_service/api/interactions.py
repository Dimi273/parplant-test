# pylint: disable=too-many-positional-arguments
"""Interaction API endpoints."""

from typing import Optional
from uuid import UUID

from crm_service.config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from crm_service.schemas import (
    InteractionCreate,
    InteractionResponse,
    PaginatedResponse,
)
from crm_service.services.interaction_service import InteractionService
from crm_service.utils.pagination import PaginationHelper
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as fastapi_status
from parlant_platform_common.database import get_tenant_session_dep
from parlant_platform_common.multi_tenancy import get_tenant_id
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/interactions", tags=["interactions"])


@router.post(
    "", response_model=InteractionResponse, status_code=fastapi_status.HTTP_201_CREATED
)
async def create_interaction(
    request: InteractionCreate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> InteractionResponse:
    """
    Create a new interaction record.

    Args:
        request: Interaction creation request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Created interaction response

    Raises:
        HTTPException: If validation fails or customer not found
    """
    service = InteractionService(session, tenant_id)
    interaction = await service.create_interaction(request)
    return InteractionResponse.model_validate(interaction)


@router.get("/{interaction_id}", response_model=InteractionResponse)
async def get_interaction(
    interaction_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> InteractionResponse:
    """
    Get interaction by ID.

    Args:
        interaction_id: Interaction ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Interaction response

    Raises:
        HTTPException: If interaction not found
    """
    service = InteractionService(session, tenant_id)
    interaction = await service.get_interaction_by_id(interaction_id)
    if not interaction:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Interaction {interaction_id} not found",
        )
    return InteractionResponse.model_validate(interaction)


@router.get("", response_model=PaginatedResponse)
async def list_interactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    customer_id: Optional[UUID] = None,
    channel: Optional[str] = None,
    sentiment: Optional[str] = None,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    List interactions with filtering and pagination.

    Args:
        page: Page number (1-indexed)
        page_size: Items per page
        customer_id: Filter by customer ID
        channel: Filter by communication channel
        sentiment: Filter by sentiment (POSITIVE, NEGATIVE, NEUTRAL)
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated interactions list
    """
    service = InteractionService(session, tenant_id)
    interactions, total = await service.list_interactions(
        page=page,
        page_size=page_size,
        customer_id=customer_id,
        channel=channel,
        sentiment=sentiment,
    )

    items = [InteractionResponse.model_validate(i) for i in interactions]
    return PaginationHelper.create_paginated_response(items, page, page_size, total)
