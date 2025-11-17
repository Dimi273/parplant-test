# pylint: disable=too-many-positional-arguments
"""Promotion API endpoints."""

from typing import Optional
from uuid import UUID

from crm_service.config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from crm_service.schemas import (
    PaginatedResponse,
    PromotionCreate,
    PromotionResponse,
    PromotionUpdate,
    PromotionUsageResponse,
    PromotionValidationResponse,
)
from crm_service.services.promotion_service import PromotionService
from crm_service.utils.pagination import PaginationHelper
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as fastapi_status
from parlant_platform_common.database import get_tenant_session_dep
from parlant_platform_common.multi_tenancy import get_tenant_id
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/promotions", tags=["promotions"])


@router.post(
    "", response_model=PromotionResponse, status_code=fastapi_status.HTTP_201_CREATED
)
async def create_promotion(
    request: PromotionCreate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PromotionResponse:
    """
    Create a new promotion.

    Args:
        request: Promotion creation request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Created promotion response

    Raises:
        HTTPException: If promotion data is invalid
    """
    try:
        service = PromotionService(session, tenant_id)
        promotion = await service.create_promotion(request)
        return PromotionResponse.model_validate(promotion)
    except ValueError as e:
        raise HTTPException(
            status_code=fastapi_status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.get("/{promotion_id}", response_model=PromotionResponse)
async def get_promotion(
    promotion_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PromotionResponse:
    """
    Get promotion by ID.

    Args:
        promotion_id: Promotion ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Promotion response

    Raises:
        HTTPException: If promotion not found
    """
    service = PromotionService(session, tenant_id)
    promotion = await service.get_promotion_by_id(promotion_id)
    if not promotion:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Promotion {promotion_id} not found",
        )
    return PromotionResponse.model_validate(promotion)


@router.get("", response_model=PaginatedResponse)
async def list_promotions(
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    promotion_type: Optional[str] = None,
    active_only: bool = Query(False),
    search: Optional[str] = None,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    List promotions with filtering and pagination.

    Args:
        page: Page number (1-indexed)
        page_size: Items per page
        promotion_type: Filter by promotion type
        active_only: Filter to only active promotions
        search: Search by name or description
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated promotion list
    """
    service = PromotionService(session, tenant_id)
    promotions, total = await service.list_promotions(
        page=page,
        page_size=page_size,
        promotion_type=promotion_type,
        active_only=active_only,
        search=search,
    )

    items = [PromotionResponse.model_validate(p) for p in promotions]
    return PaginationHelper.create_paginated_response(items, page, page_size, total)


@router.put("/{promotion_id}", response_model=PromotionResponse)
async def update_promotion(
    promotion_id: UUID,
    request: PromotionUpdate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PromotionResponse:
    """
    Update promotion information.

    Args:
        promotion_id: Promotion ID
        request: Promotion update request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Updated promotion response

    Raises:
        HTTPException: If promotion not found or data is invalid
    """
    try:
        service = PromotionService(session, tenant_id)
        promotion = await service.update_promotion(promotion_id, request)
        if not promotion:
            raise HTTPException(
                status_code=fastapi_status.HTTP_404_NOT_FOUND,
                detail=f"Promotion {promotion_id} not found",
            )
        return PromotionResponse.model_validate(promotion)
    except ValueError as e:
        raise HTTPException(
            status_code=fastapi_status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e


@router.delete("/{promotion_id}", status_code=fastapi_status.HTTP_204_NO_CONTENT)
async def delete_promotion(
    promotion_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> None:
    """
    Delete (soft delete) a promotion.

    Args:
        promotion_id: Promotion ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Raises:
        HTTPException: If promotion not found
    """
    service = PromotionService(session, tenant_id)
    success = await service.delete_promotion(promotion_id)
    if not success:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Promotion {promotion_id} not found",
        )


@router.get("/analytics/active", response_model=PaginatedResponse)
async def get_active_promotions(
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    Get active promotions (currently running).

    Args:
        page: Page number (1-indexed)
        page_size: Items per page
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated active promotions list
    """
    service = PromotionService(session, tenant_id)
    promotions, total = await service.get_active_promotions(page, page_size)

    items = [PromotionResponse.model_validate(p) for p in promotions]
    return PaginationHelper.create_paginated_response(items, page, page_size, total)


@router.get("/analytics/upcoming", response_model=PaginatedResponse)
async def get_upcoming_promotions(
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    Get upcoming promotions (not yet started).

    Args:
        page: Page number (1-indexed)
        page_size: Items per page
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated upcoming promotions list
    """
    service = PromotionService(session, tenant_id)
    promotions, total = await service.get_upcoming_promotions(page, page_size)

    items = [PromotionResponse.model_validate(p) for p in promotions]
    return PaginationHelper.create_paginated_response(items, page, page_size, total)


@router.post("/{promotion_id}/validate", response_model=PromotionValidationResponse)
async def validate_promotion(
    promotion_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PromotionValidationResponse:
    """
    Validate if a promotion is currently active.

    Args:
        promotion_id: Promotion ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Validation response indicating if promotion is valid
    """
    service = PromotionService(session, tenant_id)
    is_valid = await service.is_promotion_valid(promotion_id)

    reason = None
    if not is_valid:
        promotion = await service.get_promotion_by_id(promotion_id)
        if not promotion:
            reason = "Promotion not found"
        elif not promotion.active:
            reason = "Promotion is inactive"
        else:
            reason = "Promotion is not currently active (outside date range)"

    return PromotionValidationResponse(is_valid=is_valid, reason=reason)


@router.post(
    "/{promotion_id}/check-usage",
    response_model=PromotionUsageResponse,
)
async def check_promotion_usage(
    promotion_id: UUID,
    usage_count: int = Query(0, ge=0),
    customer_usage_count: int = Query(0, ge=0),
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PromotionUsageResponse:
    """
    Check if a promotion can be used based on usage limits.

    Args:
        promotion_id: Promotion ID
        usage_count: Current total usage count
        customer_usage_count: Current usage count per customer
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Usage validation response with remaining uses
    """
    service = PromotionService(session, tenant_id)
    can_use, reason = await service.can_use_promotion(
        promotion_id, usage_count, customer_usage_count
    )

    promotion = await service.get_promotion_by_id(promotion_id)
    remaining_uses = None
    remaining_customer_uses = None

    if promotion:
        if promotion.max_usage_limit:
            remaining_uses = max(0, promotion.max_usage_limit - usage_count)
        if promotion.max_usage_per_customer:
            remaining_customer_uses = max(
                0, promotion.max_usage_per_customer - customer_usage_count
            )

    return PromotionUsageResponse(
        can_use=can_use,
        reason=reason,
        remaining_uses=remaining_uses,
        remaining_customer_uses=remaining_customer_uses,
    )


@router.post("/{promotion_id}/increment-usage", response_model=PromotionResponse)
async def increment_promotion_usage(
    promotion_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PromotionResponse:
    """
    Increment the usage count of a promotion.

    Args:
        promotion_id: Promotion ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Updated promotion response

    Raises:
        HTTPException: If promotion not found
    """
    service = PromotionService(session, tenant_id)
    promotion = await service.increment_usage(promotion_id)
    if not promotion:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Promotion {promotion_id} not found",
        )
    return PromotionResponse.model_validate(promotion)
