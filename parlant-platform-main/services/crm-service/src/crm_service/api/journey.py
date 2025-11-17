"""Customer Journey API endpoints."""

from uuid import UUID

from crm_service.schemas import JourneyResponse
from crm_service.services.journey_service import JourneyService
from fastapi import APIRouter, Depends, HTTPException, status
from parlant_platform_common.database import get_tenant_session_dep
from parlant_platform_common.multi_tenancy import get_tenant_id
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/journeys", tags=["journeys"])


@router.get("/{customer_id}", response_model=JourneyResponse)
async def get_customer_journey(
    customer_id: UUID,
    tenant_id: str = Depends(get_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> JourneyResponse:
    """
    Get customer's journey progression.

    Args:
        customer_id: Customer ID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Customer journey information

    Raises:
        HTTPException: If customer not found
    """
    service = JourneyService(session, tenant_id)
    journey = await service.get_customer_journey(customer_id)
    if not journey:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer {customer_id} not found",
        )
    return JourneyResponse.model_validate(journey)
