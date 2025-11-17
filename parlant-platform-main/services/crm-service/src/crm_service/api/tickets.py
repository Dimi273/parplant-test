# pylint: disable=too-many-positional-arguments
"""Ticket API endpoints."""

from typing import Optional
from uuid import UUID

from crm_service.config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from crm_service.schemas import (
    PaginatedResponse,
    TicketCreate,
    TicketResponse,
    TicketSLAResponse,
    TicketUpdate,
)
from crm_service.services.ticket_service import TicketService
from crm_service.utils.pagination import PaginationHelper
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as fastapi_status
from parlant_platform_common.database import get_tenant_session_dep
from parlant_platform_common.multi_tenancy import get_tenant_id
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post(
    "", response_model=TicketResponse, status_code=fastapi_status.HTTP_201_CREATED
)
async def create_ticket(
    request: TicketCreate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> TicketResponse:
    """
    Create a new support ticket.

    Args:
        request: Ticket creation request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Created ticket response

    Raises:
        HTTPException: If validation fails or customer not found
    """
    service = TicketService(session, tenant_id)
    ticket = await service.create_ticket(request)
    return TicketResponse.model_validate(ticket)


@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(
    ticket_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> TicketResponse:
    """
    Get ticket by ID.

    Args:
        ticket_id: Ticket ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Ticket response

    Raises:
        HTTPException: If ticket not found
    """
    service = TicketService(session, tenant_id)
    ticket = await service.get_ticket_by_id(ticket_id)
    if not ticket:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Ticket {ticket_id} not found",
        )
    return TicketResponse.model_validate(ticket)


@router.get("", response_model=PaginatedResponse)
async def list_tickets(
    page: int = Query(1, ge=1),
    page_size: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    status: Optional[str] = None,
    priority: Optional[str] = None,
    customer_id: Optional[UUID] = None,
    assigned_to: Optional[UUID] = None,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PaginatedResponse:
    """
    List tickets with filtering and pagination.

    Args:
        page: Page number (1-indexed)
        page_size: Items per page
        status: Filter by ticket status
        priority: Filter by priority level
        customer_id: Filter by customer ID
        assigned_to: Filter by assigned agent ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Paginated tickets list
    """
    service = TicketService(session, tenant_id)
    tickets, total = await service.list_tickets(
        page=page,
        page_size=page_size,
        status=status,
        priority=priority,
        customer_id=customer_id,
        assigned_to=assigned_to,
    )

    items = [TicketResponse.model_validate(t) for t in tickets]
    return PaginationHelper.create_paginated_response(items, page, page_size, total)


@router.put("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: UUID,
    request: TicketUpdate,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> TicketResponse:
    """
    Update ticket information.

    Args:
        ticket_id: Ticket ID
        request: Ticket update request
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Updated ticket response

    Raises:
        HTTPException: If ticket not found
    """
    service = TicketService(session, tenant_id)
    ticket = await service.update_ticket(ticket_id, request)
    if not ticket:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Ticket {ticket_id} not found",
        )
    return TicketResponse.model_validate(ticket)


@router.get("/{ticket_id}/sla", response_model=TicketSLAResponse)
async def get_ticket_sla(
    ticket_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> TicketSLAResponse:
    """
    Get ticket SLA metrics.

    Args:
        ticket_id: Ticket ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Ticket SLA metrics

    Raises:
        HTTPException: If ticket not found
    """
    service = TicketService(session, tenant_id)
    sla = await service.get_ticket_sla(ticket_id)
    if not sla:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Ticket {ticket_id} not found",
        )
    return sla
