# pylint: disable=too-many-positional-arguments
"""Product API endpoints."""

from typing import Optional
from uuid import UUID

from crm_service.config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from crm_service.schemas import (
    PaginatedResponse,
    ProductCreate,
    ProductResponse,
    ProductUpdate,
)
from crm_service.services.product_service import ProductService
from crm_service.utils.pagination import PaginationHelper
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as fastapi_status
from parlant_platform_common.database import get_tenant_session_dep
from parlant_platform_common.multi_tenancy import get_tenant_id
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/products", tags=["products"])


@router.post(
    "", response_model=ProductResponse, status_code=fastapi_status.HTTP_201_CREATED
)
async def create_product(
    request: ProductCreate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> ProductResponse:
    """
    Create a new product.

    Args:
        request: Product creation request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Created product response

    Raises:
        HTTPException: If product already exists or validation fails
    """
    service = ProductService(session, tenant_id)
    product = await service.create_product(request)
    return ProductResponse.model_validate(product)


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> ProductResponse:
    """
    Get product by ID.

    Args:
        product_id: Product ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Product response

    Raises:
        HTTPException: If product not found
    """
    service = ProductService(session, tenant_id)
    product = await service.get_product_by_id(product_id)
    if not product:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        )
    return ProductResponse.model_validate(product)


@router.get("", response_model=PaginatedResponse)
async def list_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    category: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    List products with filtering and pagination.

    Args:
        page: Page number (1-indexed)
        page_size: Items per page
        category: Filter by product category
        status: Filter by product status
        search: Search by name or SKU
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated product list
    """
    service = ProductService(session, tenant_id)
    products, total = await service.list_products(
        page=page,
        page_size=page_size,
        category=category,
        status=status,
        search=search,
    )

    items = [ProductResponse.model_validate(p) for p in products]
    return PaginationHelper.create_paginated_response(items, page, page_size, total)


@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: UUID,
    request: ProductUpdate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> ProductResponse:
    """
    Update product information.

    Args:
        product_id: Product ID
        request: Product update request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Updated product response

    Raises:
        HTTPException: If product not found
    """
    service = ProductService(session, tenant_id)
    product = await service.update_product(product_id, request)
    if not product:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        )
    return ProductResponse.model_validate(product)


@router.delete("/{product_id}", status_code=fastapi_status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> None:
    """
    Delete (soft delete) a product.

    Args:
        product_id: Product ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Raises:
        HTTPException: If product not found
    """
    service = ProductService(session, tenant_id)
    success = await service.delete_product(product_id)
    if not success:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Product {product_id} not found",
        )


@router.get("/category/{category}", response_model=PaginatedResponse)
async def get_products_by_category(
    category: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    Get products by category.

    Args:
        category: Product category
        page: Page number (1-indexed)
        page_size: Items per page
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated products list for the category
    """
    service = ProductService(session, tenant_id)
    products, total = await service.get_products_by_category(
        category, page, page_size
    )

    items = [ProductResponse.model_validate(p) for p in products]
    return PaginationHelper.create_paginated_response(items, page, page_size, total)


@router.get("/analytics/low-stock", response_model=PaginatedResponse)
async def get_low_stock_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    Get products with low stock (below warning level).

    Args:
        page: Page number (1-indexed)
        page_size: Items per page
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated low stock products list
    """
    service = ProductService(session, tenant_id)
    products, total = await service.get_low_stock_products(page, page_size)

    items = [ProductResponse.model_validate(p) for p in products]
    return PaginationHelper.create_paginated_response(items, page, page_size, total)
