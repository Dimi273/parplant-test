"""Order service for managing orders."""

from typing import Optional
from uuid import UUID

from crm_service.schemas import OrderCreate, OrderUpdate
from crm_service.services.base_service import BaseService
from parlant_platform_common.database.models import Customer, Order, OrderItem
from sqlalchemy import and_, desc, func, select


class OrderService(BaseService):
    """Service for managing orders."""

    async def create_order(self, request: OrderCreate) -> Order:
        """
        Create a new order from request.

        Args:
            request: Order creation request

        Returns:
            Created order object

        Raises:
            Exception: If order creation fails
        """
        # Verify customer exists
        customer = await self.execute_query(
            select(Customer).where(
                and_(
                    Customer.id == request.customer_id,
                    Customer.tenant_id == UUID(self.tenant_id),
                    Customer.deleted_at.is_(None),
                )
            )
        )

        if not customer:
            raise ValueError(f"Customer {request.customer_id} not found")

        # Calculate total amount
        total_amount = sum(
            (item.unit_price - (item.discount_amount or 0)) * item.quantity
            for item in request.items
        )

        # Create order
        order = Order(
            tenant_id=UUID(self.tenant_id),
            customer_id=request.customer_id,
            status="PENDING",
            total_amount=total_amount,
            shipping_address=request.shipping_address,
            billing_address=request.billing_address or request.shipping_address,
            notes=request.notes,
        )

        order = await self.save_and_refresh(order)

        # Create order items
        for item in request.items:
            order_item = OrderItem(
                tenant_id=UUID(self.tenant_id),
                order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                discount_amount=item.discount_amount or 0.0,
            )
            await self.save_and_refresh(order_item)

        await self.commit()
        self.log_action("CREATE", order.id, f"customer_id={order.customer_id}")

        return order

    async def get_order_by_id(self, order_id: UUID) -> Optional[Order]:
        """
        Get order by ID.

        Args:
            order_id: Order ID

        Returns:
            Order object or None if not found
        """
        return await self.execute_query(
            select(Order).where(
                and_(
                    Order.id == order_id,
                    Order.tenant_id == UUID(self.tenant_id),
                    Order.deleted_at.is_(None),
                )
            )
        )

    async def list_orders(
        self,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        customer_id: Optional[UUID] = None,
    ) -> tuple[list[Order], int]:
        """
        List orders with filtering and pagination.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            status: Filter by order status
            customer_id: Filter by customer ID

        Returns:
            Tuple of (orders list, total count)
        """
        filters = [
            Order.tenant_id == UUID(self.tenant_id),
            Order.deleted_at.is_(None),
        ]

        if status:
            filters.append(Order.status == status)

        if customer_id:
            filters.append(Order.customer_id == customer_id)

        # Count total
        count_query = select(func.count(Order.id)).where(and_(*filters))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(Order)
            .where(and_(*filters))
            .order_by(desc(Order.created_at))
            .offset(offset)
            .limit(page_size)
        )

        orders = await self.execute_query_all(query)
        return orders, total

    async def update_order(
        self, order_id: UUID, request: OrderUpdate
    ) -> Optional[Order]:
        """
        Update order information.

        Args:
            order_id: Order ID
            request: Update request

        Returns:
            Updated order or None if not found
        """
        order = await self.get_order_by_id(order_id)
        if not order:
            return None

        # Update fields
        if request.status is not None:
            order.status = request.status
        if request.shipping_address is not None:
            order.shipping_address = request.shipping_address
        if request.billing_address is not None:
            order.billing_address = request.billing_address
        if request.notes is not None:
            order.notes = request.notes

        order = await self.save_and_refresh(order)
        await self.commit()
        self.log_action("UPDATE", order.id)

        return order

    async def cancel_order(self, order_id: UUID) -> bool:
        """
        Cancel an order.

        Args:
            order_id: Order ID

        Returns:
            True if cancelled, False if not found or cannot cancel
        """
        order = await self.get_order_by_id(order_id)
        if not order:
            return False

        # Only allow cancellation if order is in certain states
        if order.status not in ["PENDING", "CONFIRMED"]:
            return False

        order.status = "CANCELLED"
        order = await self.save_and_refresh(order)
        await self.commit()
        self.log_action("CANCEL", order.id)

        return True
