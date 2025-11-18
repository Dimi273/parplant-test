# pylint: disable=too-many-positional-arguments
"""Product service for managing product-related business logic."""

from typing import Optional
from uuid import UUID

from crm_service.schemas import ProductCreate, ProductUpdate
from crm_service.services.base_service import BaseService
from parlant_platform_common.database.models import Product
from sqlalchemy import and_, desc, func, or_, select


class ProductService(BaseService):
    """Service for managing products."""

    async def create_product(self, request: ProductCreate) -> Product:
        """
        Create a new product.

        Args:
            request: Product creation request

        Returns:
            Created product object

        Raises:
            ValueError: If product with same SKU already exists
            Exception: If product creation fails
        """
        # Check if product with SKU already exists for this tenant
        existing = await self.execute_query(
            select(Product).where(
                and_(
                    Product.tenant_id == UUID(self.tenant_id),
                    Product.sku == request.sku,
                    Product.deleted_at.is_(None),
                )
            )
        )

        if existing:
            raise ValueError(
                f"Product with SKU {request.sku} already exists for this tenant"
            )

        # Create product
        product = Product(
            tenant_id=UUID(self.tenant_id),
            sku=request.sku,
            name=request.name,
            description=request.description,
            category=request.category,
            price=request.price,
            currency=request.currency,
            stock_quantity=request.stock_quantity,
            stock_warning_level=request.stock_warning_level,
            status=request.status,
            classifications=request.classifications,
            warranty_period_days=request.warranty_period_days,
            return_policy_days=request.return_policy_days,
            shipping_methods=request.shipping_methods,
            payment_methods=request.payment_methods,
        )

        product = await self.save_and_refresh(product)
        self.log_action("CREATE", product.id, f"sku={product.sku}")

        return product

    async def get_product_by_id(self, product_id: UUID) -> Optional[Product]:
        """
        Get product by ID.

        Args:
            product_id: Product ID

        Returns:
            Product object or None if not found
        """
        return await self.execute_query(
            select(Product).where(
                and_(
                    Product.id == product_id,
                    Product.tenant_id == UUID(self.tenant_id),
                    Product.deleted_at.is_(None),
                )
            )
        )

    async def get_product_by_sku(self, sku: str) -> Optional[Product]:
        """
        Get product by SKU.

        Args:
            sku: Product SKU

        Returns:
            Product object or None if not found
        """
        return await self.execute_query(
            select(Product).where(
                and_(
                    Product.sku == sku,
                    Product.tenant_id == UUID(self.tenant_id),
                    Product.deleted_at.is_(None),
                )
            )
        )

    async def list_products(
        self,
        page: int = 1,
        page_size: int = 20,
        category: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
    ) -> tuple[list[Product], int]:
        """
        List products with filtering and pagination.

        Args:
            page: Page number (1-indexed)
            page_size: Items per page
            category: Filter by category
            status: Filter by status
            search: Search by name or SKU

        Returns:
            Tuple of (products list, total count)
        """
        # Build filters
        filters = [
            Product.tenant_id == UUID(self.tenant_id),
            Product.deleted_at.is_(None),
        ]

        if category:
            filters.append(Product.category == category)

        if status:
            filters.append(Product.status == status)

        if search:
            search_pattern = f"%{search}%"
            filters.append(
                or_(
                    Product.name.ilike(search_pattern),
                    Product.sku.ilike(search_pattern),
                )
            )

        # Count total
        count_query = select(func.count(Product.id)).where(and_(*filters))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(Product)
            .where(and_(*filters))
            .order_by(desc(Product.created_at))
            .offset(offset)
            .limit(page_size)
        )

        products = await self.execute_query_all(query)
        return products, total

    async def update_product(
        self, product_id: UUID, request: ProductUpdate
    ) -> Optional[Product]:
        """
        Update product information.

        Args:
            product_id: Product ID
            request: Update request

        Returns:
            Updated product or None if not found
        """
        product = await self.get_product_by_id(product_id)
        if not product:
            return None

        # Apply updates from request
        self._apply_product_updates(product, request)

        product = await self.save_and_refresh(product)
        await self.commit()
        self.log_action("UPDATE", product.id)

        return product

    def _apply_product_updates(
        self, product: Product, request: ProductUpdate
    ) -> None:
        """
        Apply updates to product from request.

        Args:
            product: Product object to update
            request: Update request with optional fields
        """
        # pylint: disable=too-many-branches
        updates = {
            "name": request.name,
            "description": request.description,
            "category": request.category,
            "price": request.price,
            "currency": request.currency,
            "stock_quantity": request.stock_quantity,
            "stock_warning_level": request.stock_warning_level,
            "status": request.status,
            "classifications": request.classifications,
            "warranty_period_days": request.warranty_period_days,
            "return_policy_days": request.return_policy_days,
            "shipping_methods": request.shipping_methods,
            "payment_methods": request.payment_methods,
        }

        for field, value in updates.items():
            if value is not None:
                setattr(product, field, value)

    async def delete_product(self, product_id: UUID) -> bool:
        """
        Delete (soft delete) a product.

        Args:
            product_id: Product ID

        Returns:
            True if deleted, False if not found
        """
        product = await self.get_product_by_id(product_id)
        if not product:
            return False

        product.deleted_at = func.now()
        product = await self.save_and_refresh(product)
        await self.commit()
        self.log_action("DELETE", product.id)

        return True

    async def get_products_by_category(
        self, category: str, page: int = 1, page_size: int = 20
    ) -> tuple[list[Product], int]:
        """
        Get products by category.

        Args:
            category: Product category
            page: Page number (1-indexed)
            page_size: Items per page

        Returns:
            Tuple of (products list, total count)
        """
        return await self.list_products(
            page=page, page_size=page_size, category=category
        )

    async def get_low_stock_products(
        self, page: int = 1, page_size: int = 20
    ) -> tuple[list[Product], int]:
        """
        Get products with low stock (below warning level).

        Args:
            page: Page number (1-indexed)
            page_size: Items per page

        Returns:
            Tuple of (products list, total count)
        """
        filters = [
            Product.tenant_id == UUID(self.tenant_id),
            Product.deleted_at.is_(None),
            Product.stock_quantity <= Product.stock_warning_level,
        ]

        # Count total
        count_query = select(func.count(Product.id)).where(and_(*filters))
        count_result = await self.session.execute(count_query)
        total = count_result.scalar() or 0

        # Fetch paginated results
        offset = (page - 1) * page_size
        query = (
            select(Product)
            .where(and_(*filters))
            .order_by(Product.stock_quantity)
            .offset(offset)
            .limit(page_size)
        )

        products = await self.execute_query_all(query)
        return products, total
