# pylint: disable=too-many-ancestors, duplicate-code
"""Product domain models."""

from datetime import datetime
from decimal import Decimal

from parlant_platform_common.config import ProductRelationType, ProductStatus
from parlant_platform_common.database.base import TenantSoftDeleteBaseModel
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship


class Product(TenantSoftDeleteBaseModel):
    """
    Product catalog model.
    Represents items available for purchase with pricing, inventory, and policies.
    """

    __tablename__ = "products"

    # Basic product information
    sku: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=False,  # Unique per tenant, enforced via multi-column unique constraint
        comment="Stock Keeping Unit",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        comment="Product name",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Detailed product description",
    )
    category: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Product category for organization",
    )

    # Product specifications
    classifications: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Product classifications as JSON (tags, types, etc.)",
    )

    # Pricing
    price: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        comment="Current product price",
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="USD",
        comment="Currency code (ISO 4217)",
    )

    # Inventory
    stock_quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Available stock quantity",
    )
    stock_warning_level: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=10,
        comment="Threshold for low stock warnings",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ProductStatus.ACTIVE.value,
        index=True,
        comment="Product availability status",
    )

    # Policies
    warranty_period_days: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        default=None,
        comment="Warranty period in days",
    )
    return_policy_days: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        default=None,
        comment="Return window in days after purchase",
    )
    shipping_methods: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Supported shipping methods and costs as JSON",
    )
    payment_methods: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Accepted payment methods as JSON",
    )

    # Relationships
    product_relations: Mapped[list["ProductRelation"]] = relationship(
        "ProductRelation",
        foreign_keys="ProductRelation.source_product_id",
        back_populates="source_product",
        cascade="all, delete-orphan",
    )
    related_products: Mapped[list["ProductRelation"]] = relationship(
        "ProductRelation",
        foreign_keys="ProductRelation.related_product_id",
        back_populates="related_product",
    )

    # Composite unique constraint (tenant + sku)
    __table_args__ = (
        Index("ix_products_tenant_sku", "tenant_id", "sku"),
        Index("ix_products_tenant_category", "tenant_id", "category"),
        Index("ix_products_tenant_status", "tenant_id", "status"),
        Index("ix_products_tenant_active", "tenant_id", "deleted_at"),
        Index("ix_products_tenant_created", "tenant_id", "created_at"),
    )


class ProductRelation(TenantSoftDeleteBaseModel):
    """
    Product relationship model.
    Represents relationships between products (similar, frequently bought together, etc.).
    Bidirectional relationships for recommendations.
    """

    __tablename__ = "product_relations"

    # Foreign keys
    source_product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        comment="Source product ID",
    )
    related_product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        comment="Related product ID",
    )

    # Relationship type
    relation_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ProductRelationType.SIMILAR.value,
        index=True,
        comment="Type of relationship (similar, frequently_bought_together, etc.)",
    )

    # Metadata
    relevance_score: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=0.0,
        comment="Relevance score (0-100) for ranking recommendations",
    )
    promoted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether this relation should be promoted in recommendations",
    )

    # Relationships to Product models
    source_product: Mapped["Product"] = relationship(
        "Product",
        foreign_keys=[source_product_id],
        back_populates="product_relations",
    )
    related_product: Mapped["Product"] = relationship(
        "Product",
        foreign_keys=[related_product_id],
        back_populates="related_products",
    )

    __table_args__ = (
        Index("ix_product_relations_tenant_source", "tenant_id", "source_product_id"),
        Index("ix_product_relations_relation_type", "tenant_id", "relation_type"),
        Index("ix_product_relations_tenant_active", "tenant_id", "deleted_at"),
        Index("ix_product_relations_tenant_created", "tenant_id", "created_at"),
        Index("ix_product_relations_source_product_id", "source_product_id"),
        Index("ix_product_relations_related_product_id", "related_product_id"),
    )


class Promotion(TenantSoftDeleteBaseModel):
    """
    Promotion program model.
    Represents marketing promotions with time windows, participating products, and rules.
    """

    __tablename__ = "promotions"

    # Basic information
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        comment="Promotion name/title",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Detailed promotion description and terms",
    )

    # Promotion type and discount
    promotion_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Type of promotion (percentage_discount, fixed_discount, etc.)",
    )
    discount_value: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        comment="Discount amount or percentage value",
    )
    discount_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Discount unit (percentage or fixed amount)",
    )

    # Eligibility and scope
    participating_products: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="List of product IDs eligible for this promotion (NULL means all)",
    )
    minimum_order_value: Mapped[Decimal | None] = mapped_column(
        Numeric(15, 2),
        nullable=True,
        default=None,
        comment="Minimum order value to qualify for promotion",
    )
    maximum_discount: Mapped[Decimal | None] = mapped_column(
        Numeric(15, 2),
        nullable=True,
        default=None,
        comment="Maximum discount cap if applicable",
    )

    # Timeline
    start_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
        comment="Promotion start date and time",
    )
    end_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
        comment="Promotion end date and time",
    )

    # Rules and constraints
    max_usage_limit: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        default=None,
        comment="Maximum number of times this promotion can be used",
    )
    max_usage_per_customer: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        default=None,
        comment="Maximum uses per unique customer",
    )
    combinable_with_other_promotions: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether this can be combined with other active promotions",
    )
    combinable_promotions: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="List of promotion IDs this can be combined with",
    )

    # Status and metadata
    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
        comment="Whether promotion is currently active",
    )
    usage_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of times this promotion has been used",
    )

    __table_args__ = (
        Index("ix_promotions_tenant_active", "tenant_id", "active"),
        Index("ix_promotions_tenant_dates", "tenant_id", "start_date", "end_date"),
        Index("ix_promotions_tenant_type", "tenant_id", "promotion_type"),
        Index("ix_promotions_tenant_deleted", "tenant_id", "deleted_at"),
        Index("ix_promotions_tenant_created", "tenant_id", "created_at"),
    )
