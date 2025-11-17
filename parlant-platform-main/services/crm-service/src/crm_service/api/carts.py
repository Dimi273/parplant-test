"""Cart API endpoints."""

from uuid import UUID

from crm_service.config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from crm_service.schemas import (
    CartCheckoutRequest,
    CartCreate,
    CartResponse,
    CartUpdate,
    OrderResponse,
    PaginatedResponse,
)
from crm_service.services.cart_service import CartService
from crm_service.utils.pagination import PaginationHelper
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as fastapi_status
from parlant_platform_common.database import get_tenant_session_dep
from parlant_platform_common.multi_tenancy import get_tenant_id
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/carts", tags=["carts"])


@router.post(
    "", response_model=CartResponse, status_code=fastapi_status.HTTP_201_CREATED
)
async def create_cart(
    request: CartCreate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> CartResponse:
    """
    Create a new shopping cart.

    Args:
        request: Cart creation request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Created cart response

    Raises:
        HTTPException: If validation fails or customer not found
    """
    service = CartService(session, tenant_id)
    cart = await service.create_cart(request)
    return CartResponse.model_validate(cart)


@router.get("/{cart_id}", response_model=CartResponse)
async def get_cart(
    cart_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> CartResponse:
    """
    Get cart by ID.

    Args:
        cart_id: Cart ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Cart response

    Raises:
        HTTPException: If cart not found
    """
    service = CartService(session, tenant_id)
    cart = await service.get_cart_by_id(cart_id)
    if not cart:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Cart {cart_id} not found",
        )
    return CartResponse.model_validate(cart)


@router.put("/{cart_id}", response_model=CartResponse)
async def update_cart(
    cart_id: UUID,
    request: CartUpdate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> CartResponse:
    """
    Update cart items.

    Args:
        cart_id: Cart ID
        request: Cart update request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Updated cart response

    Raises:
        HTTPException: If cart not found
    """
    service = CartService(session, tenant_id)
    cart = await service.update_cart(cart_id, request)
    if not cart:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Cart {cart_id} not found",
        )
    return CartResponse.model_validate(cart)


@router.post("/{cart_id}/checkout", response_model=OrderResponse)
async def checkout_cart(
    cart_id: UUID,
    request: CartCheckoutRequest,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> OrderResponse:
    """
    Convert cart to order (checkout).

    Args:
        cart_id: Cart ID
        request: Checkout request with shipping/billing addresses
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Created order response

    Raises:
        HTTPException: If cart not found or empty
    """
    service = CartService(session, tenant_id)
    order = await service.checkout_cart(cart_id, request)
    if not order:
        raise HTTPException(
            status_code=fastapi_status.HTTP_400_BAD_REQUEST,
            detail="Cart not found or is empty",
        )
    return OrderResponse.model_validate(order)


@router.delete("/{cart_id}", status_code=fastapi_status.HTTP_204_NO_CONTENT)
async def delete_cart(
    cart_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> None:
    """
    Delete a cart.

    Args:
        cart_id: Cart ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Raises:
        HTTPException: If cart not found
    """
    service = CartService(session, tenant_id)
    success = await service.delete_cart(cart_id)
    if not success:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Cart {cart_id} not found",
        )


@router.get("/abandoned", response_model=PaginatedResponse)
async def get_abandoned_carts(
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    Get abandoned carts for recovery campaigns.

    Args:
        page: Page number (1-indexed)
        page_size: Items per page
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated abandoned carts list
    """
    service = CartService(session, tenant_id)
    carts, total = await service.get_abandoned_carts(page, page_size)

    items = [CartResponse.model_validate(c) for c in carts]
    return PaginationHelper.create_paginated_response(items, page, page_size, total)
