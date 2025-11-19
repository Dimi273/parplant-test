# pylint: disable=too-many-ancestors
"""Order and transaction domain models."""

from datetime import datetime
from decimal import Decimal

from parlant_platform_common.config import (
    OrderStatus,
    PaymentStatus,
    ShippingMethod,
    ShippingStatus,
)
from parlant_platform_common.database.base import (
    AuditedBaseModel,
    TenantSoftDeleteBaseModel,
)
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


class Order(AuditedBaseModel):
    """
    Order model representing customer purchases.
    Tracks order lifecycle from creation through fulfillment with full audit trail.
    """

    __tablename__ = "orders"

    # Order identification
    order_number: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Human-readable order number (unique per tenant)",
    )
    customer_id: Mapped[str] = mapped_column(
        ForeignKey("customers.id"),
        nullable=False,
        index=True,
        comment="Reference to customer who placed order",
    )

    # Order status and timeline
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=OrderStatus.PENDING.value,
        index=True,
        comment="Current order status",
    )
    expected_delivery_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="Expected delivery date",
    )
    actual_delivery_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="Actual delivery date",
    )

    # Financial information
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        comment="Order subtotal before discounts and taxes",
    )
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        comment="Tax amount",
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        comment="Total discount applied",
    )
    shipping_cost: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        comment="Shipping cost",
    )
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        index=True,
        comment="Total order amount (subtotal + tax + shipping - discount)",
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="USD",
        comment="Currency code (ISO 4217)",
    )

    # Applied promotions and metadata
    applied_promotions: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Array of applied promotion IDs and discount amounts",
    )
    customer_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Special instructions or notes from customer",
    )
    agent_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Internal notes from support/sales agents",
    )

    # Flags
    is_guest_checkout: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether order was placed via guest checkout",
    )

    # Relationships
    order_items: Mapped[list["OrderItem"]] = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )
    payment: Mapped["Payment | None"] = relationship(
        "Payment",
        back_populates="order",
        cascade="all, delete-orphan",
        uselist=False,
    )
    shipping: Mapped["Shipping | None"] = relationship(
        "Shipping",
        back_populates="order",
        cascade="all, delete-orphan",
        uselist=False,
    )

    __table_args__ = (
        Index("ix_orders_tenant_order_number", "tenant_id", "order_number"),
        Index("ix_orders_tenant_customer", "tenant_id", "customer_id"),
        Index("ix_orders_tenant_status", "tenant_id", "status"),
        Index("ix_orders_tenant_created", "tenant_id", "created_at"),
        Index("ix_orders_tenant_active", "tenant_id", "deleted_at"),
        Index("ix_orders_created_by", "created_by", "created_at"),
    )


class OrderItem(TenantSoftDeleteBaseModel):
    """
    Individual line item in an order.
    Represents a product quantity with pricing and applied promotions.
    """

    __tablename__ = "order_items"

    # Foreign key relationships
    order_id: Mapped[str] = mapped_column(
        ForeignKey("orders.id"),
        nullable=False,
        index=True,
        comment="Reference to parent order",
    )
    product_id: Mapped[str] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
        comment="Reference to ordered product",
    )

    # Quantity and pricing
    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Quantity ordered",
    )
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        comment="Price per unit at time of order",
    )
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        comment="quantity * unit_price before discounts",
    )

    # Applied promotions
    applied_promotions: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Array of promotion IDs applied to this line item",
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        comment="Discount applied to this line item",
    )

    # Fulfillment
    fulfilled_quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Quantity that has been shipped",
    )
    returned_quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Quantity that has been returned",
    )

    # Relationships
    order: Mapped[Order] = relationship(
        "Order",
        back_populates="order_items",
    )

    __table_args__ = (
        Index("ix_order_items_tenant_order", "tenant_id", "order_id"),
        Index("ix_order_items_tenant_product", "tenant_id", "product_id"),
        Index("ix_order_items_tenant_active", "tenant_id", "deleted_at"),
        Index("ix_order_items_tenant_created", "tenant_id", "created_at"),
    )


class Payment(TenantSoftDeleteBaseModel):
    """
    Payment transaction model.
    Tracks payment processing with method, status, and transaction details.
    """

    __tablename__ = "payments"

    # Foreign key
    order_id: Mapped[str] = mapped_column(
        ForeignKey("orders.id"),
        nullable=False,
        index=True,
        comment="Reference to associated order",
    )

    # Payment identification
    payment_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=False,  # Unique per tenant
        comment="External payment gateway transaction ID",
    )
    reference_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Internal reference number for tracking",
    )

    # Payment details
    method: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Payment method (cash, credit_card, bank_transfer, etc.)",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=PaymentStatus.PENDING.value,
        index=True,
        comment="Payment status (pending, completed, failed, refunded)",
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        comment="Payment amount",
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="USD",
        comment="Currency code",
    )

    # Timestamps
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        index=True,
        comment="When payment was successfully processed",
    )
    refunded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="When refund was processed (if any)",
    )

    # Additional details
    masked_account_number: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Masked payment account (e.g., **** **** **** 4242)",
    )
    payment_metadata: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Additional payment gateway metadata",
    )
    failure_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Reason for payment failure if applicable",
    )

    # Relationships
    order: Mapped[Order] = relationship(
        "Order",
        back_populates="payment",
    )

    __table_args__ = (
        Index("ix_payments_tenant_order", "tenant_id", "order_id"),
        Index("ix_payments_tenant_payment_id", "tenant_id", "payment_id"),
        Index("ix_payments_tenant_status", "tenant_id", "status"),
        Index("ix_payments_tenant_active", "tenant_id", "deleted_at"),
        Index("ix_payments_tenant_created", "tenant_id", "created_at"),
    )


class Shipping(TenantSoftDeleteBaseModel):
    """
    Shipping tracking model.
    Tracks shipment status, carrier information, and delivery timeline.
    """

    __tablename__ = "shippings"

    # Foreign key
    order_id: Mapped[str] = mapped_column(
        ForeignKey("orders.id"),
        nullable=False,
        index=True,
        comment="Reference to associated order",
    )

    # Shipping identification
    shipping_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=False,  # Unique per tenant
        comment="Shipping/fulfillment ID",
    )
    tracking_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Carrier tracking number",
    )

    # Shipping details
    method: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ShippingMethod.STANDARD.value,
        comment="Shipping method (standard, express, same_day, pickup)",
    )
    carrier: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Shipping carrier name (FedEx, UPS, DHL, etc.)",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ShippingStatus.PENDING.value,
        index=True,
        comment="Shipping status (pending, in_transit, delivered, failed)",
    )

    # Shipping address
    recipient_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Recipient name",
    )
    address_line1: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Street address",
    )
    address_line2: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Apartment, suite, etc.",
    )
    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="City",
    )
    state: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="State/Province",
    )
    postal_code: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Postal code",
    )
    country: Mapped[str] = mapped_column(
        String(2),
        nullable=False,
        comment="Country code (ISO 3166-1 alpha-2)",
    )

    # Timeline
    shipped_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        index=True,
        comment="When shipment was dispatched",
    )
    estimated_delivery_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="Estimated delivery date",
    )
    actual_delivery_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="Actual delivery date",
    )

    # Additional details
    shipping_cost: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        comment="Shipping cost",
    )
    weight_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2),
        nullable=True,
        comment="Total shipment weight in kilograms",
    )
    tracking_metadata: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Tracking events and carrier metadata",
    )
    delivery_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Delivery notes or special instructions",
    )

    # Relationships
    order: Mapped[Order] = relationship(
        "Order",
        back_populates="shipping",
    )

    __table_args__ = (
        Index("ix_shippings_tenant_order", "tenant_id", "order_id"),
        Index("ix_shippings_tenant_tracking", "tenant_id", "tracking_number"),
        Index("ix_shippings_tenant_status", "tenant_id", "status"),
        Index("ix_shippings_tenant_active", "tenant_id", "deleted_at"),
        Index("ix_shippings_tenant_created", "tenant_id", "created_at"),
    )


class Cart(TenantSoftDeleteBaseModel):
    """
    Shopping cart model.
    Represents in-progress purchases and abandoned carts for recovery campaigns.
    """

    __tablename__ = "carts"

    # Customer reference
    customer_id: Mapped[str] = mapped_column(
        ForeignKey("customers.id"),
        nullable=False,
        index=True,
        comment="Reference to cart owner",
    )

    # Cart status
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="active",
        index=True,
        comment="Cart status (active, abandoned, converted, expired)",
    )

    # Cart contents
    items: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default={},
        comment="Array of cart items: [{product_id, quantity, added_at, unit_price}]",
    )

    # Pricing
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        comment="Cart subtotal",
    )
    applied_promotions: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Applied promotion IDs and discount amounts",
    )
    estimated_total: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        comment="Estimated total with tax and shipping",
    )

    # Timeline and recovery
    abandoned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="When cart was marked as abandoned",
    )
    recovered: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether abandoned cart was recovered",
    )
    recovery_email_sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="When recovery email was sent",
    )

    # Metadata
    session_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Session ID if anonymous user",
    )

    __table_args__ = (
        Index("ix_carts_tenant_customer", "tenant_id", "customer_id"),
        Index("ix_carts_tenant_status", "tenant_id", "status"),
        Index("ix_carts_tenant_abandoned", "tenant_id", "abandoned_at"),
        Index("ix_carts_tenant_active", "tenant_id", "deleted_at"),
        Index("ix_carts_tenant_created", "tenant_id", "created_at"),
    )
