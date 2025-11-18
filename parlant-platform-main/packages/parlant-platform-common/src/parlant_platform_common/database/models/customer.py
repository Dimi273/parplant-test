# pylint: disable=too-many-ancestors, duplicate-code
"""Customer domain models."""

from datetime import datetime
from decimal import Decimal

from parlant_platform_common.config import CustomerSegment, CustomerStatus
from parlant_platform_common.database.base import AuditedBaseModel, BaseModel
from sqlalchemy import Boolean, DateTime, Index, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column


class CustomerTier(BaseModel):
    """
    Customer tier configuration model.
    System-wide configuration for multi-tenancy isolation strategies.
    Not tenant-scoped as it's a platform configuration.
    """

    __tablename__ = "customer_tiers"

    # Tier identification
    tier_name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
        comment="Tier name (e.g., TIER1, TIER2, TIER3)",
    )
    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Human-readable tier display name",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Tier description and capabilities",
    )

    # Isolation strategy
    isolation_strategy: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="discriminator",
        comment="Isolation strategy (discriminator, schema, isolated_db)",
    )

    # Policies and configuration
    policies: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Tier-specific policies (rate limits, features, etc.)",
    )
    metadata_: Mapped[dict] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        default=None,
        comment="Additional tier metadata",
    )

    # Status
    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        comment="Whether tier is available for new customers",
    )


class Customer(AuditedBaseModel):
    """
    Customer model representing individuals or organizations.
    Comprehensive tracking of identity, behavior, interaction history, and business status.
    Includes full audit trail (created_by, updated_by).
    """

    __tablename__ = "customers"

    # Customer identification
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        comment="Customer name or organization name",
    )
    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        comment="Primary email address",
    )
    phone: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        comment="Contact phone number",
    )
    customer_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="individual",
        comment="Type (individual, business, organization)",
    )

    # Demographics
    country: Mapped[str | None] = mapped_column(
        String(2),
        nullable=True,
        comment="Country code (ISO 3166-1 alpha-2)",
    )
    region: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Region or state",
    )
    demographics: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Demographic data (age group, industry, company size, etc.)",
    )

    # Customer segmentation and status
    segment: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=CustomerSegment.SME.value,
        index=True,
        comment="Customer segment (SME, B2B, ENTERPRISE, INSTITUTIONAL)",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=CustomerStatus.NEW.value,
        index=True,
        comment="Customer lifecycle status (NEW, QUALIFIED, PROPOSAL, WON, LOST, CHURNED)",
    )

    # Business potential and ranking
    ranking_score: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=0.0,
        index=True,
        comment="Customer ranking score for prioritization",
    )
    segment_tier: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Tier within segment for specialized handling",
    )
    conversion_likelihood: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=0.0,
        comment="Probability of conversion (0-100)",
    )
    opportunity_value: Mapped[Decimal | None] = mapped_column(
        Numeric(15, 2),
        nullable=True,
        default=None,
        comment="Estimated lifetime value or deal size",
    )

    # Transaction and purchase behavior
    total_revenue: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        comment="Total revenue from this customer",
    )
    total_orders: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total number of orders placed",
    )
    average_order_value: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        comment="Average order value",
    )
    last_order_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="Date of most recent order",
    )
    viewed_products: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Array of viewed product IDs and timestamps",
    )
    abandoned_carts: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Abandoned cart details and recovery campaigns",
    )
    purchase_history: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Summary of purchase patterns and product preferences",
    )

    # Interaction history and preferences
    total_interactions: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total number of interactions (chat, email, phone, etc.)",
    )
    preferred_language: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="en",
        comment="Preferred language for communications (ISO 639-1)",
    )
    preferred_channel: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Preferred contact channel (chat, email, phone, etc.)",
    )
    preferred_contact_time: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Preferred time range for contact",
    )
    common_questions: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Frequent questions and resolutions",
    )
    contact_history: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Structured contact history with interaction summaries",
    )
    average_resolution_time_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Average minutes to resolve customer issues",
    )

    # Quality metrics
    satisfaction_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
        default=None,
        comment="Customer satisfaction score (0-100)",
    )
    feedback_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total feedback submissions",
    )
    churn_risk: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=0.0,
        comment="Churn risk score (0-100)",
    )
    inactive_days: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Days since last interaction",
    )

    # Preferences and settings
    privacy_settings: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Communication and data sharing preferences",
    )
    blocked: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether customer is blocked from service",
    )
    blocked_reason: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Reason for blocking if applicable",
    )

    __table_args__ = (
        Index("ix_customers_tenant_email", "tenant_id", "email"),
        Index("ix_customers_tenant_status", "tenant_id", "status"),
        Index("ix_customers_tenant_segment", "tenant_id", "segment"),
        Index("ix_customers_tenant_ranking", "tenant_id", "ranking_score"),
        Index("ix_customers_tenant_inactive", "tenant_id", "inactive_days"),
        Index("ix_customers_tenant_active", "tenant_id", "deleted_at"),
        Index("ix_customers_created_by", "created_by", "created_at"),
    )
