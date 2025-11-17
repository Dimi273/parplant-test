# pylint: disable=too-many-positional-arguments
"""Order API endpoints."""

from typing import Optional
from uuid import UUID

from crm_service.config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from crm_service.schemas import (
    OrderCreate,
    OrderResponse,
    OrderUpdate,
    PaginatedResponse,
)
from crm_service.services.order_service import OrderService
from crm_service.utils.pagination import PaginationHelper
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as fastapi_status
from parlant_platform_common.database import get_tenant_session_dep
from parlant_platform_common.multi_tenancy import get_tenant_id
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post(
    "", response_model=OrderResponse, status_code=fastapi_status.HTTP_201_CREATED
)
async def create_order(
    request: OrderCreate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> OrderResponse:
    """
    Create a new order.

    Args:
        request: Order creation request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Created order response

    Raises:
        HTTPException: If validation fails or customer not found
    """
    service = OrderService(session, tenant_id)
    order = await service.create_order(request)
    return OrderResponse.model_validate(order)


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> OrderResponse:
    """
    Get order by ID.

    Args:
        order_id: Order ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Order response

    Raises:
        HTTPException: If order not found
    """
    service = OrderService(session, tenant_id)
    order = await service.get_order_by_id(order_id)
    if not order:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )
    return OrderResponse.model_validate(order)


@router.get("", response_model=PaginatedResponse)
async def list_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    status: Optional[str] = None,
    customer_id: Optional[UUID] = None,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    List orders with filtering and pagination.

    Args:
        page: Page number (1-indexed)
        page_size: Items per page
        status: Filter by order status
        customer_id: Filter by customer ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated orders list
    """
    service = OrderService(session, tenant_id)
    orders, total = await service.list_orders(
        page=page,
        page_size=page_size,
        status=status,
        customer_id=customer_id,
    )

    items = [OrderResponse.model_validate(o) for o in orders]
    return PaginationHelper.create_paginated_response(items, page, page_size, total)


@router.put("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: UUID,
    request: OrderUpdate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> OrderResponse:
    """
    Update order status or details.

    Args:
        order_id: Order ID
        request: Order update request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Updated order response

    Raises:
        HTTPException: If order not found
    """
    service = OrderService(session, tenant_id)
    order = await service.update_order(order_id, request)
    if not order:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )
    return OrderResponse.model_validate(order)


@router.delete("/{order_id}", status_code=fastapi_status.HTTP_204_NO_CONTENT)
async def cancel_order(
    order_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> None:
    """
    Cancel an order.

    Args:
        order_id: Order ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Raises:
        HTTPException: If order not found or cannot be cancelled
    """
    service = OrderService(session, tenant_id)
    success = await service.cancel_order(order_id)
    if not success:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found or cannot be cancelled",
        )
