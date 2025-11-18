"""Journey service for tracking customer journeys."""

from typing import Optional
from uuid import UUID

from crm_service.schemas import JourneyPhaseResponse, JourneyResponse
from crm_service.services.base_service import BaseService
from parlant_platform_common.database.models import Journey
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from .customer_service import CustomerService


class JourneyService(BaseService):
    """Service for tracking customer journeys."""

    def __init__(self, session: AsyncSession, tenant_id: str) -> None:
        super().__init__(session, tenant_id)
        self.customer_service = CustomerService(session, tenant_id)

    async def get_journey(self, customer_id: UUID) -> Journey:
        """
        Get or create customer journey.

        Args:
            customer_id: Customer ID

        Returns:
            Journey object
        """
        journey = await self.execute_query(
            select(Journey).where(
                and_(
                    Journey.customer_id == customer_id,
                    Journey.tenant_id == UUID(self.tenant_id),
                    Journey.deleted_at.is_(None),
                )
            )
        )
        return journey

    async def get_customer_journey(
        self, customer_id: UUID
    ) -> Optional[JourneyResponse]:
        """
        Get customer's journey progression.

        Args:
            customer_id: Customer ID

        Returns:
            Journey information or None if customer not found
        """
        # Verify customer exists

        customer = await self.customer_service.get_customer_by_id(customer_id)
        if not customer:
            return None

        # Get or create journey
        journey = await self.get_journey(customer_id)

        if not journey:
            # Create new journey if doesn't exist
            journey = Journey(
                tenant_id=UUID(self.tenant_id),
                customer_id=customer_id,
                current_phase="AWARENESS",
            )
            journey = await self.save_and_refresh(journey)
            await self.commit()

        # Build journey response
        phases = [
            JourneyPhaseResponse(
                phase="AWARENESS",
                entered_at=journey.created_at,
            ),
            JourneyPhaseResponse(
                phase="CONSIDERATION",
            ),
            JourneyPhaseResponse(
                phase="DECISION",
            ),
            JourneyPhaseResponse(
                phase="RETENTION",
            ),
            JourneyPhaseResponse(
                phase="LOYALTY",
            ),
        ]

        return JourneyResponse(
            customer_id=journey.customer_id,
            tenant_id=journey.tenant_id,
            current_phase=journey.current_phase,
            phases=phases,
            total_interactions=customer.total_interactions,
            total_purchases=customer.total_orders,
            estimated_lifetime_value=customer.total_revenue,
            updated_at=journey.updated_at,
        )

    async def update_journey_phase(
        self, customer_id: UUID, phase: str
    ) -> Optional[Journey]:
        """
        Update customer's journey phase.

        Args:
            customer_id: Customer ID
            phase: New journey phase

        Returns:
            Updated journey or None if not found
        """
        journey = await self.get_journey(customer_id)

        if not journey:
            return None

        journey.current_phase = phase
        journey = await self.save_and_refresh(journey)
        await self.commit()
        self.log_action("UPDATE", journey.id, f"phase={phase}")

        return journey
