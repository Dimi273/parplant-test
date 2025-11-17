# pylint: disable=too-many-positional-arguments
"""Customer API endpoints."""

from typing import Optional
from uuid import UUID

from crm_service.config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from crm_service.schemas import (
    CustomerCreate,
    CustomerResponse,
    CustomerUpdate,
    PaginatedResponse,
)
from crm_service.services.customer_service import CustomerService
from crm_service.utils.pagination import PaginationHelper
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as fastapi_status
from parlant_platform_common.database import get_tenant_session_dep
from parlant_platform_common.multi_tenancy import get_tenant_id
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post(
    "", response_model=CustomerResponse, status_code=fastapi_status.HTTP_201_CREATED
)
async def create_customer(
    request: CustomerCreate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> CustomerResponse:
    """
    Create a new customer.

    Args:
        request: Customer creation request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Created customer response

    Raises:
        HTTPException: If customer already exists or validation fails
    """
    service = CustomerService(session, tenant_id)
    customer = await service.create_customer(request)
    return CustomerResponse.model_validate(customer)


@router.get("/{customer_id}", response_model=CustomerResponse)
async def get_customer(
    customer_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> CustomerResponse:
    """
    Get customer by ID.

    Args:
        customer_id: Customer ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Customer response

    Raises:
        HTTPException: If customer not found
    """
    service = CustomerService(session, tenant_id)
    customer = await service.get_customer_by_id(customer_id)
    if not customer:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Customer {customer_id} not found",
        )
    return CustomerResponse.model_validate(customer)


@router.get("", response_model=PaginatedResponse)
async def list_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    segment: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    List customers with filtering and pagination.

    Args:
        page: Page number (1-indexed)
        page_size: Items per page
        segment: Filter by customer segment
        status: Filter by customer status
        search: Search by name or email
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated customer list
    """
    service = CustomerService(session, tenant_id)
    customers, total = await service.list_customers(
        page=page,
        page_size=page_size,
        segment=segment,
        status=status,
        search=search,
    )

    items = [CustomerResponse.model_validate(c) for c in customers]
    return PaginationHelper.create_paginated_response(items, page, page_size, total)


@router.put("/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: UUID,
    request: CustomerUpdate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> CustomerResponse:
    """
    Update customer information.

    Args:
        customer_id: Customer ID
        request: Customer update request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Updated customer response

    Raises:
        HTTPException: If customer not found
    """
    service = CustomerService(session, tenant_id)
    customer = await service.update_customer(customer_id, request)
    if not customer:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Customer {customer_id} not found",
        )
    return CustomerResponse.model_validate(customer)


@router.delete("/{customer_id}", status_code=fastapi_status.HTTP_204_NO_CONTENT)
async def delete_customer(
    customer_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> None:
    """
    Delete (soft delete) a customer.

    Args:
        customer_id: Customer ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Raises:
        HTTPException: If customer not found
    """
    service = CustomerService(session, tenant_id)
    success = await service.delete_customer(customer_id)
    if not success:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Customer {customer_id} not found",
        )


@router.get("/{customer_id}/interactions")
async def get_customer_interactions(
    customer_id: UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    Get customer's interactions.

    Args:
        customer_id: Customer ID
        page: Page number (1-indexed)
        page_size: Items per page
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated interactions list

    Raises:
        HTTPException: If customer not found
    """
    service = CustomerService(session, tenant_id)

    # Verify customer exists
    customer = await service.get_customer_by_id(customer_id)
    if not customer:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Customer {customer_id} not found",
        )

    interactions, total = await service.get_customer_interactions(
        customer_id, page, page_size
    )

    return PaginationHelper.create_paginated_response(
        interactions, page, page_size, total
    )


@router.get("/{customer_id}/journey")
async def get_customer_journey(
    customer_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> dict:
    """
    Get customer's journey status.

    Args:
        customer_id: Customer ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Customer journey information

    Raises:
        HTTPException: If customer not found
    """
    service = CustomerService(session, tenant_id)

    # Verify customer exists
    customer = await service.get_customer_by_id(customer_id)
    if not customer:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Customer {customer_id} not found",
        )

    journey = await service.get_customer_journey(customer_id)
    return journey


@router.get("/analytics/segments")
async def get_customer_segments(
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> dict:
    """
    Get customer segmentation analytics.

    Args:
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Segmentation analytics data
    """
    service = CustomerService(session, tenant_id)
    segments = await service.get_customer_segments()
    return {"segments": segments}
