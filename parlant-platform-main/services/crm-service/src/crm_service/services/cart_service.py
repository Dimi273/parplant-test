# pylint: disable=duplicate-code
"""Cart service for managing shopping carts."""

from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

from crm_service.config import ABANDONED_CART_THRESHOLD_HOURS
from crm_service.schemas import CartCheckoutRequest, CartCreate, CartUpdate
from crm_service.services.base_service import BaseService
from parlant_platform_common.database.models import Cart, Order, OrderItem
from sqlalchemy import and_, desc, func, select


class CartService(BaseService):
    """Service for managing shopping carts."""

    async def create_cart(self, request: CartCreate) -> Cart:
        """
        Create a new shopping cart.

        Args:
            request: Cart creation request

        Returns:
            Created cart object
        """
        cart = Cart(
            tenant_id=UUID(self.tenant_id),
            customer_id=request.customer_id,
        )

        cart = await self.save_and_refresh(cart)

        # Add items if provided
        if request.items:
            for item in request.items:
                order_item = OrderItem(
                    tenant_id=UUID(self.tenant_id),
                    order_id=cart.id,
                    product_id=item.product_id,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    discount_amount=item.discount_amount,
                )
                await self.save_and_refresh(order_item)

        await self.commit()
        self.log_action("CREATE", cart.id, f"customer_id={cart.customer_id}")

        return cart

    async def get_cart_by_id(self, cart_id: UUID) -> Optional[Cart]:
        """
        Get cart by ID.

        Args:
            cart_id: Cart ID

        Returns:
            Cart object or None if not found
        """
        return await self.execute_query(
            select(Cart).where(
                and_(
                    Cart.id == cart_id,
                    Cart.tenant_id == UUID(self.tenant_id),
                    Cart.deleted_at.is_(None),
                )
            )
        )

    async def update_cart(self, cart_id: UUID, request: CartUpdate) -> Optional[Cart]:
        """
        Update cart items.

        Args:
            cart_id: Cart ID
            request: Update request

        Returns:
            Updated cart or None if not found
        """
        cart = await self.get_cart_by_id(cart_id)
        if not cart:
            return None

        # Delete existing items
        await self.session.execute(
            select(OrderItem).where(OrderItem.order_id == cart_id)
        )
        existing_items = await self.execute_query_all(
            select(OrderItem).where(OrderItem.order_id == cart_id)
        )
        for item in existing_items:
            item.deleted_at = func.now()
            await self.save_and_refresh(item)

        # Add new items
        for item in request.items:
            order_item = OrderItem(
                tenant_id=UUID(self.tenant_id),
                order_id=cart.id,
                product_id=item.product_id,
                quantity=item.quantity,
            )
            await self.save_and_refresh(order_item)

        cart = await self.save_and_refresh(cart)
        await self.commit()
        self.log_action("UPDATE", cart.id)

        return cart

    async def checkout_cart(
        self, cart_id: UUID, request: CartCheckoutRequest
    ) -> Optional[Order]:
        """
        Convert cart to order (checkout).

        Args:
            cart_id: Cart ID
            request: Checkout request

        Returns:
            Created order or None if cart not found/empty
        """
        cart = await self.get_cart_by_id(cart_id)
        if not cart:
            return None

        # Get cart items
        order_items = await self.execute_query_all(
            select(OrderItem).where(
                and_(
                    OrderItem.order_id == cart.id,
                    OrderItem.deleted_at.is_(None),
                )
            )
        )

        if not order_items:
            return None

        # Calculate total amount
        total_amount = 0.0
        for item in order_items:
            # In a real app, you'd fetch product price from product service
            total_amount += item.quantity * 100.0  # Placeholder price

        # Create order
        order = Order(
            tenant_id=UUID(self.tenant_id),
            customer_id=cart.customer_id,
            status="PENDING",
            total_amount=total_amount,
            shipping_address=request.shipping_address,
            billing_address=request.billing_address or request.shipping_address,
            notes=request.notes,
        )

        order = await self.save_and_refresh(order)

        # Create order items from cart items
        for item in order_items:
            order_item = OrderItem(
                tenant_id=UUID(self.tenant_id),
                order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                discount_amount=item.discount_amount,
            )
            await self.save_and_refresh(order_item)

        await self.commit()
        self.log_action("CHECKOUT", order.id, f"from_cart={cart_id}")

        return order

    async def delete_cart(self, cart_id: UUID) -> bool:
        """
        Delete a cart.

        Args:
            cart_id: Cart ID

        Returns:
            True if deleted, False if not found
        """
        cart = await self.get_cart_by_id(cart_id)
        if not cart:
            return False

        await self.session.execute(
            select(OrderItem).where(OrderItem.order_id == cart.id)
        )
        await self.commit()
        self.log_action("DELETE", cart.id)
        return True

    async def get_abandoned_carts(
        self, page: int = 1, page_size: int = 20
    ) -> tuple[list[Cart], int]:
        """
        Get abandoned carts for recovery campaigns.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page

        Returns:
            Tuple of (carts list, total count)
        """
        # Carts are abandoned if not updated for ABANDONED_CART_THRESHOLD_HOURS
        threshold = datetime.utcnow() - timedelta(hours=ABANDONED_CART_THRESHOLD_HOURS)

        filters = [
            Cart.tenant_id == UUID(self.tenant_id),
            Cart.deleted_at.is_(None),
            Cart.updated_at < threshold,
            Cart.abandoned_at.is_(None),
        ]

        # Count total
        count_query = select(func.count(Order.id)).where(and_(*filters))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(Order)
            .where(and_(*filters))
            .order_by(desc(Cart.updated_at))
            .offset(offset)
            .limit(page_size)
        )

        carts = await self.execute_query_all(query)

        # Mark carts as abandoned
        for cart in carts:
            cart.abandoned_at = datetime.utcnow()
            await self.save_and_refresh(cart)

        await self.commit()

        return carts, total
