# pylint: disable=too-many-positional-arguments
"""Interaction service for managing customer interactions."""

from typing import Optional
from uuid import UUID

from crm_service.schemas import InteractionCreate
from crm_service.services.generic_service import GenericCRUDService
from parlant_platform_common.database.models.interaction import Interaction


class InteractionService(GenericCRUDService[Interaction]):
    """Service for managing interactions."""

    model_class = Interaction

    async def create_interaction(self, request: InteractionCreate) -> Interaction:
        """
        Create a new interaction record.

        Args:
            request: Interaction creation request

        Returns:
            Created interaction object
        """
        interaction = Interaction(
            tenant_id=UUID(self.tenant_id),
            customer_id=request.customer_id,
            channel=request.channel,
            interaction_type=request.interaction_type,
            conversation_log={"content": request.content},
            duration_seconds=request.duration_seconds,
            metadata=request.metadata or {},
        )

        return await self.create(interaction)

    async def list_interactions(
        self,
        page: int = 1,
        page_size: int = 20,
        customer_id: Optional[UUID] = None,
        channel: Optional[str] = None,
        sentiment: Optional[str] = None,
    ) -> tuple[list[Interaction], int]:
        """
        List interactions with filtering and pagination.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            customer_id: Filter by customer ID
            channel: Filter by communication channel
            sentiment: Filter by sentiment analysis result

        Returns:
            Tuple of (interactions list, total count)
        """
        filters = []

        if customer_id:
            filters.append(Interaction.customer_id == customer_id)

        if channel:
            filters.append(Interaction.channel == channel)

        if sentiment:
            filters.append(Interaction.sentiment == sentiment)

        return await self.list_all(page, page_size, filters)
