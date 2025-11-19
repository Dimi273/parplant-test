# pylint: disable=too-many-positional-arguments
"""Promotion service for managing promotion-related business logic."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from crm_service.schemas import PromotionCreate, PromotionUpdate
from crm_service.services.base_service import BaseService
from parlant_platform_common.database.models import Promotion
from sqlalchemy import and_, desc, func, or_, select


class PromotionService(BaseService):
    """Service for managing promotions."""

    async def create_promotion(self, request: PromotionCreate) -> Promotion:
        """
        Create a new promotion.

        Args:
            request: Promotion creation request

        Returns:
            Created promotion object

        Raises:
            ValueError: If promotion data is invalid
            Exception: If promotion creation fails
        """
        # Validate dates
        if request.start_date >= request.end_date:
            raise ValueError("Promotion start_date must be before end_date")

        # Create promotion
        promotion = Promotion(
            tenant_id=UUID(self.tenant_id),
            name=request.name,
            description=request.description,
            promotion_type=request.promotion_type,
            discount_value=request.discount_value,
            discount_type=request.discount_type,
            participating_products=request.participating_products,
            minimum_order_value=request.minimum_order_value,
            maximum_discount=request.maximum_discount,
            start_date=request.start_date,
            end_date=request.end_date,
            max_usage_limit=request.max_usage_limit,
            max_usage_per_customer=request.max_usage_per_customer,
            combinable_with_other_promotions=request.combinable_with_other_promotions,
            combinable_promotions=request.combinable_promotions,
            active=request.active,
        )

        promotion = await self.save_and_refresh(promotion)
        self.log_action("CREATE", promotion.id, f"name={promotion.name}")

        return promotion

    async def get_promotion_by_id(self, promotion_id: UUID) -> Optional[Promotion]:
        """
        Get promotion by ID.

        Args:
            promotion_id: Promotion ID

        Returns:
            Promotion object or None if not found
        """
        return await self.execute_query(
            select(Promotion).where(
                and_(
                    Promotion.id == promotion_id,
                    Promotion.tenant_id == UUID(self.tenant_id),
                    Promotion.deleted_at.is_(None),
                )
            )
        )

    async def list_promotions(
        self,
        page: int = 1,
        page_size: int = 20,
        promotion_type: Optional[str] = None,
        active_only: bool = False,
        search: Optional[str] = None,
    ) -> tuple[list[Promotion], int]:
        """
        List promotions with filtering and pagination.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            promotion_type: Filter by promotion type
            active_only: Filter to only active promotions
            search: Search by name or description

        Returns:
            Tuple of (promotions list, total count)
        """
        # Build filters
        filters = [
            Promotion.tenant_id == UUID(self.tenant_id),
            Promotion.deleted_at.is_(None),
        ]

        if promotion_type:
            filters.append(Promotion.promotion_type == promotion_type)

        if active_only:
            filters.append(Promotion.active.is_(True))

        if search:
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Promotion.name.ilike(search_pattern),
                    Promotion.description.ilike(search_pattern),
                )
            )

        # Count total
        count_query = select(func.count(Promotion.id)).where(and_(*filters))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(Promotion)
            .where(and_(*filters))
            .order_by(desc(Promotion.created_at))
            .offset(offset)
            .limit(page_size)
        )

        promotions = await self.execute_query_all(query)
        return promotions, total

    async def update_promotion(
        self, promotion_id: UUID, request: PromotionUpdate
    ) -> Optional[Promotion]:
        """
        Update promotion information.

        Args:
            promotion_id: Promotion ID
            request: Update request

        Returns:
            Updated promotion or None if not found

        Raises:
            ValueError: If promotion data is invalid
        """
        promotion = await self.get_promotion_by_id(promotion_id)
        if not promotion:
            return None

        # Validate dates if both are provided
        start_date = request.start_date or promotion.start_date
        end_date = request.end_date or promotion.end_date
        if start_date >= end_date:
            raise ValueError("Promotion start_date must be before end_date")

        # Update fields from request
        self._apply_promotion_updates(promotion, request)

        promotion = await self.save_and_refresh(promotion)
        await self.commit()
        self.log_action("UPDATE", promotion.id)

        return promotion

    def _apply_promotion_updates(
        self, promotion: Promotion, request: PromotionUpdate
    ) -> None:
        """
        Apply updates to promotion from request.

        Args:
            promotion: Promotion object to update
            request: Update request with optional fields
        """
        # pylint: disable=too-many-branches
        updates = {
            "name": request.name,
            "description": request.description,
            "promotion_type": request.promotion_type,
            "discount_value": request.discount_value,
            "discount_type": request.discount_type,
            "participating_products": request.participating_products,
            "minimum_order_value": request.minimum_order_value,
            "maximum_discount": request.maximum_discount,
            "start_date": request.start_date,
            "end_date": request.end_date,
            "max_usage_limit": request.max_usage_limit,
            "max_usage_per_customer": request.max_usage_per_customer,
            "combinable_with_other_promotions": request.combinable_with_other_promotions,
            "combinable_promotions": request.combinable_promotions,
            "active": request.active,
        }

        for field, value in updates.items():
            if value is not None:
                setattr(promotion, field, value)

    async def delete_promotion(self, promotion_id: UUID) -> bool:
        """
        Delete (soft delete) a promotion.

        Args:
            promotion_id: Promotion ID

        Returns:
            True if deleted, False if not found
        """
        promotion = await self.get_promotion_by_id(promotion_id)
        if not promotion:
            return False

        promotion.deleted_at = func.now()
        promotion = await self.save_and_refresh(promotion)
        await self.commit()
        self.log_action("DELETE", promotion.id)

        return True

    async def get_active_promotions(
        self, page: int = 1, page_size: int = 20
    ) -> tuple[list[Promotion], int]:
        """
        Get active promotions (currently running).

        Args:
            page: Page number (1-indexed)
            page_size: Items per page

        Returns:
            Tuple of (promotions list, total count)
        """
        now = datetime.utcnow()
        filters = [
            Promotion.tenant_id == UUID(self.tenant_id),
            Promotion.deleted_at.is_(None),
            Promotion.active.is_(True),
            Promotion.start_date <= now,
            Promotion.end_date >= now,
        ]

        # Count total
        count_query = select(func.count(Promotion.id)).where(and_(*filters))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(Promotion)
            .where(and_(*filters))
            .order_by(desc(Promotion.start_date))
            .offset(offset)
            .limit(page_size)
        )

        promotions = await self.execute_query_all(query)
        return promotions, total

    async def get_upcoming_promotions(
        self, page: int = 1, page_size: int = 20
    ) -> tuple[list[Promotion], int]:
        """
        Get upcoming promotions (not yet started).

        Args:
            page: Page number (1-indexed)
            page_size: Items per page

        Returns:
            Tuple of (promotions list, total count)
        """
        now = datetime.utcnow()
        filters = [
            Promotion.tenant_id == UUID(self.tenant_id),
            Promotion.deleted_at.is_(None),
            Promotion.active.is_(True),
            Promotion.start_date > now,
        ]

        # Count total
        count_query = select(func.count(Promotion.id)).where(and_(*filters))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(Promotion)
            .where(and_(*filters))
            .order_by(Promotion.start_date)
            .offset(offset)
            .limit(page_size)
        )

        promotions = await self.execute_query_all(query)
        return promotions, total

    async def is_promotion_valid(self, promotion_id: UUID) -> bool:
        """
        Check if promotion is valid and currently active.

        Args:
            promotion_id: Promotion ID

        Returns:
            True if promotion is valid and active
        """
        promotion = await self.get_promotion_by_id(promotion_id)
        if not promotion or not promotion.active:
            return False

        now = datetime.utcnow()
        return promotion.start_date <= now <= promotion.end_date

    async def can_use_promotion(
        self,
        promotion_id: UUID,
        usage_count: int = 0,
        customer_usage_count: int = 0,
    ) -> tuple[bool, Optional[str]]:
        """
        Check if promotion can be used based on limits.

        Args:
            promotion_id: Promotion ID
            usage_count: Current usage count
            customer_usage_count: Current usage count per customer

        Returns:
            Tuple of (can_use: bool, reason: Optional[str])
        """
        promotion = await self.get_promotion_by_id(promotion_id)
        if not promotion:
            return False, "Promotion not found"

        # Check if promotion is active
        if not await self.is_promotion_valid(promotion_id):
            return False, "Promotion is not currently active"

        # Check usage limit
        if promotion.max_usage_limit and usage_count >= promotion.max_usage_limit:
            return False, "Promotion usage limit reached"

        # Check per-customer limit
        if (
            promotion.max_usage_per_customer
            and customer_usage_count >= promotion.max_usage_per_customer
        ):
            return False, "Customer usage limit for this promotion reached"

        return True, None

    async def increment_usage(self, promotion_id: UUID) -> Optional[Promotion]:
        """
        Increment the usage count of a promotion.

        Args:
            promotion_id: Promotion ID

        Returns:
            Updated promotion or None if not found
        """
        promotion = await self.get_promotion_by_id(promotion_id)
        if not promotion:
            return None

        promotion.usage_count += 1
        promotion = await self.save_and_refresh(promotion)
        await self.commit()
        self.log_action("INCREMENT_USAGE", promotion.id)

        return promotion
