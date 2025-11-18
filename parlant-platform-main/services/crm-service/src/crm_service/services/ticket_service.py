# pylint: disable=too-many-positional-arguments, not-callable
"""Ticket service for managing support tickets."""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from crm_service.config import SLA_RESOLUTION_TIME_HOURS, SLA_RESPONSE_TIME_HOURS
from crm_service.schemas import TicketCreate, TicketSLAResponse, TicketUpdate
from crm_service.services.base_service import BaseService
from parlant_platform_common.database.models import Ticket
from sqlalchemy import and_, desc, func, select


class TicketService(BaseService):
    """Service for managing support tickets."""

    async def create_ticket(self, request: TicketCreate) -> Ticket:
        """
        Create a new support ticket.

        Args:
            request: Ticket creation request

        Returns:
            Created ticket object
        """
        # Calculate SLA deadlines
        priority = request.priority or "MEDIUM"
        response_hours = SLA_RESPONSE_TIME_HOURS.get(priority, 24)
        resolution_hours = SLA_RESOLUTION_TIME_HOURS.get(priority, 72)

        now = datetime.utcnow()
        sla_response_deadline = now + timedelta(hours=response_hours)
        sla_resolution_deadline = now + timedelta(hours=resolution_hours)

        ticket = Ticket(
            tenant_id=UUID(self.tenant_id),
            customer_id=request.customer_id,
            title=request.title,
            description=request.description,
            status="OPEN",
            priority=priority,
            category=request.category,
            assigned_to=request.assigned_to,
            sla_response_deadline=sla_response_deadline,
            sla_resolution_deadline=sla_resolution_deadline,
        )

        ticket = await self.save_and_refresh(ticket)
        await self.commit()
        self.log_action("CREATE", ticket.id, f"customer_id={ticket.customer_id}")

        return ticket

    async def get_ticket_by_id(self, ticket_id: UUID) -> Optional[Ticket]:
        """
        Get ticket by ID.

        Args:
            ticket_id: Ticket ID

        Returns:
            Ticket object or None if not found
        """
        return await self.execute_query(
            select(Ticket).where(
                and_(
                    Ticket.id == ticket_id,
                    Ticket.tenant_id == UUID(self.tenant_id),
                    Ticket.deleted_at.is_(None),
                )
            )
        )

    async def list_tickets(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        customer_id: Optional[UUID] = None,
        assigned_to: Optional[UUID] = None,
    ) -> tuple[list[Ticket], int]:
        """
        List tickets with filtering and pagination.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            status: Filter by ticket status
            priority: Filter by priority level
            customer_id: Filter by customer ID
            assigned_to: Filter by assigned agent ID

        Returns:
            Tuple of (tickets list, total count)
        """
        filters = [
            Ticket.tenant_id == UUID(self.tenant_id),
            Ticket.deleted_at.is_(None),
        ]

        if status:
            filters.append(Ticket.status == status)

        if priority:
            filters.append(Ticket.priority == priority)

        if customer_id:
            filters.append(Ticket.customer_id == customer_id)

        if assigned_to:
            filters.append(Ticket.assigned_to == assigned_to)

        # Count total
        count_query = select(func.count(Ticket.id)).where(and_(*filters))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(Ticket)
            .where(and_(*filters))
            .order_by(desc(Ticket.created_at))
            .offset(offset)
            .limit(page_size)
        )

        tickets = await self.execute_query_all(query)
        return tickets, total

    async def update_ticket(
        self, ticket_id: UUID, request: TicketUpdate
    ) -> Optional[Ticket]:
        """
        Update ticket information.

        Args:
            ticket_id: Ticket ID
            request: Update request

        Returns:
            Updated ticket or None if not found
        """
        ticket = await self.get_ticket_by_id(ticket_id)
        if not ticket:
            return None

        # Update fields
        if request.status is not None:
            ticket.status = request.status
            if request.status == "RESOLVED":
                ticket.resolved_at = datetime.utcnow()

        if request.priority is not None:
            ticket.priority = request.priority

        if request.description is not None:
            ticket.description = request.description

        if request.assigned_to is not None:
            ticket.assigned_to = request.assigned_to

        if request.resolution_notes is not None:
            ticket.resolution_notes = request.resolution_notes

        if ticket.status == "OPEN" and ticket.responded_at is None:
            ticket.responded_at = datetime.utcnow()

        ticket = await self.save_and_refresh(ticket)
        await self.commit()
        self.log_action("UPDATE", ticket.id)

        return ticket

    async def get_ticket_sla(self, ticket_id: UUID) -> Optional[TicketSLAResponse]:
        """
        Get ticket SLA metrics.

        Args:
            ticket_id: Ticket ID

        Returns:
            SLA metrics or None if ticket not found
        """
        ticket = await self.get_ticket_by_id(ticket_id)
        if not ticket:
            return None

        # Calculate response time
        response_time_hours: Optional[float] = None
        response_sla_met: Optional[bool] = None

        if ticket.responded_at:
            response_time_hours = (
                ticket.responded_at - ticket.created_at
            ).total_seconds() / 3600
            response_sla_met = ticket.responded_at <= ticket.sla_response_deadline

        # Calculate resolution time
        resolution_time_hours: Optional[float] = None
        resolution_sla_met: Optional[bool] = None

        if ticket.resolved_at:
            resolution_time_hours = (
                ticket.resolved_at - ticket.created_at
            ).total_seconds() / 3600
            resolution_sla_met = ticket.resolved_at <= ticket.sla_resolution_deadline

        return TicketSLAResponse(
            ticket_id=ticket.id,
            status=ticket.status,
            priority=ticket.priority,
            response_deadline=ticket.sla_response_deadline,
            resolution_deadline=ticket.sla_resolution_deadline,
            responded_at=ticket.responded_at,
            resolved_at=ticket.resolved_at,
            response_time_hours=response_time_hours,
            resolution_time_hours=resolution_time_hours,
            response_sla_met=response_sla_met,
            resolution_sla_met=resolution_sla_met,
        )
