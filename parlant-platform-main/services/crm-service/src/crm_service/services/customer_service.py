# pylint: disable=too-many-positional-arguments
"""Customer service for managing customer-related business logic."""

from typing import Optional
from uuid import UUID

from crm_service.schemas import CustomerCreate, CustomerUpdate
from crm_service.services.base_service import BaseService
from parlant_platform_common.database.models import Customer, Interaction
from sqlalchemy import and_, desc, func, or_, select


class CustomerService(BaseService):
    """Service for managing customers."""

    async def create_customer(self, request: CustomerCreate) -> Customer:
        """
        Create a new customer.

        Args:
            request: Customer creation request

        Returns:
            Created customer object

        Raises:
            Exception: If customer creation fails
        """
        # Check if customer with email already exists
        existing = await self.execute_query(
            select(Customer).where(
                and_(
                    Customer.tenant_id == UUID(self.tenant_id),
                    Customer.email == request.email,
                )
            )
        )

        if existing:
            raise ValueError(f"Customer with email {request.email} already exists")

        # Create customer
        customer = Customer(
            tenant_id=UUID(self.tenant_id),
            name=request.name,
            email=request.email,
            phone=request.phone,
            customer_type=request.customer_type,
            segment=request.segment,
            location=request.location,
            company_name=request.company_name,
            industry=request.industry,
            status="NEW",
        )

        customer = await self.save_and_refresh(customer)
        self.log_action("CREATE", customer.id, f"email={customer.email}")

        return customer

    async def get_customer_by_id(self, customer_id: UUID) -> Optional[Customer]:
        """
        Get customer by ID.

        Args:
            customer_id: Customer ID

        Returns:
            Customer object or None if not found
        """
        return await self.execute_query(
            select(Customer).where(
                and_(
                    Customer.id == customer_id,
                    Customer.tenant_id == UUID(self.tenant_id),
                    Customer.deleted_at.is_(None),
                )
            )
        )

    async def list_customers(
        self,
        page: int = 1,
        page_size: int = 20,
        segment: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> tuple[list[Customer], int]:
        """
        List customers with filtering and pagination.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            segment: Filter by segment
            status: Filter by status
            search: Search by name or email

        Returns:
            Tuple of (customers list, total count)
        """
        # Build filters
        filters = [
            Customer.tenant_id == UUID(self.tenant_id),
            Customer.deleted_at.is_(None),
        ]

        if segment:
            filters.append(Customer.segment == segment)

        if status:
            filters.append(Customer.status == status)

        if search:
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Customer.name.ilike(search_pattern),
                    Customer.email.ilike(search_pattern),
                )
            )

        # Count total
        count_query = select(func.count(Customer.id)).where(and_(*filters))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(Customer)
            .where(and_(*filters))
            .order_by(desc(Customer.created_at))
            .offset(offset)
            .limit(page_size)
        )

        customers = await self.execute_query_all(query)
        return customers, total

    async def update_customer(
        self, customer_id: UUID, request: CustomerUpdate
    ) -> Optional[Customer]:
        """
        Update customer information.

        Args:
            customer_id: Customer ID
            request: Update request

        Returns:
            Updated customer or None if not found
        """
        customer = await self.get_customer_by_id(customer_id)
        if not customer:
            return None

        # Update fields
        if request.name is not None:
            customer.name = request.name
        if request.email is not None:
            customer.email = request.email
        if request.phone is not None:
            customer.phone = request.phone
        if request.customer_type is not None:
            customer.customer_type = request.customer_type
        if request.segment is not None:
            customer.segment = request.segment
        if request.status is not None:
            customer.status = request.status
        if request.location is not None:
            customer.location = request.location
        if request.company_name is not None:
            customer.company_name = request.company_name
        if request.industry is not None:
            customer.industry = request.industry

        customer = await self.save_and_refresh(customer)
        await self.commit()
        self.log_action("UPDATE", customer.id)

        return customer

    async def delete_customer(self, customer_id: UUID) -> bool:
        """
        Delete (soft delete) a customer.

        Args:
            customer_id: Customer ID

        Returns:
            True if deleted, False if not found
        """
        customer = await self.get_customer_by_id(customer_id)
        if not customer:
            return False

        customer.deleted_at = func.now()
        customer = await self.save_and_refresh(customer)
        await self.commit()
        self.log_action("DELETE", customer.id)

        return True

    async def get_customer_interactions(
        self,
        customer_id: UUID,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Interaction], int]:
        """
        Get customer's interactions.

        Args:
            customer_id: Customer ID
            page: Page number (1-indexed)
            page_size: Items per page

        Returns:
            Tuple of (interactions list, total count)
        """
        filters = [
            Interaction.customer_id == customer_id,
            Interaction.tenant_id == UUID(self.tenant_id),
            Interaction.deleted_at.is_(None),
        ]

        # Count total
        count_query = select(func.count(Interaction.id)).where(and_(*filters))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(Interaction)
            .where(and_(*filters))
            .order_by(desc(Interaction.created_at))
            .offset(offset)
            .limit(page_size)
        )

        interactions = await self.execute_query_all(query)
        return interactions, total

    async def get_customer_segments(self) -> list[dict]:
        """
        Get customer segmentation summary.

        Returns:
            List of segment summaries
        """
        query = (
            select(
                Customer.segment,
                func.count(Customer.id).label("count"),
                func.avg(Customer.total_revenue).label("avg_revenue"),
            )
            .where(
                and_(
                    Customer.tenant_id == UUID(self.tenant_id),
                    Customer.deleted_at.is_(None),
                )
            )
            .group_by(Customer.segment)
        )

        results = await self.execute_query_all(query)

        segments = []
        for segment, count, avg_revenue in results:
            segments.append(
                {
                    "segment": segment,
                    "count": count,
                    "avg_revenue": avg_revenue or 0.0,
                }
            )

        return segments
