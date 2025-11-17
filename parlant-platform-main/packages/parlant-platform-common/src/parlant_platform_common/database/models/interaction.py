# pylint: disable=too-many-ancestors
"""Interaction and support domain models."""

from datetime import datetime
from decimal import Decimal

from parlant_platform_common.config import Sentiment, TicketPriority, TicketStatus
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


class Interaction(TenantSoftDeleteBaseModel):
    """
    Customer interaction model.
    Represents single communications (chat, email, phone, etc.) with full conversation history.
    """

    __tablename__ = "interactions"

    # Customer and reference
    customer_id: Mapped[str] = mapped_column(
        ForeignKey("customers.id"),
        nullable=False,
        index=True,
        comment="Reference to customer",
    )
    journey_id: Mapped[str | None] = mapped_column(
        ForeignKey("journeys.id"),
        nullable=True,
        default=None,
        comment="Associated customer journey phase",
    )

    # Interaction channel and direction
    channel: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Contact channel (chat, email, phone, sms, whatsapp, facebook, web_form)",
    )
    direction: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Direction (inbound, outbound)",
    )

    # Conversation content
    subject: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Interaction subject (for email, tickets)",
    )
    conversation_log: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default={},
        comment="Array of messages: [{timestamp, sender, sender_type, message_text, attachments}]",
    )

    # Analysis and sentiment
    sentiment: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=Sentiment.NEUTRAL.value,
        comment="Sentiment analysis result (positive, neutral, negative)",
    )
    keywords: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Extracted keywords and entities from conversation",
    )

    # Performance metrics
    response_time_seconds: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        default=None,
        comment="Time to first response in seconds",
    )
    resolution_time_seconds: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        default=None,
        comment="Time to resolution in seconds",
    )
    customer_satisfaction_rating: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        default=None,
        comment="Customer satisfaction rating (1-5) after interaction",
    )

    # Outcomes
    resolved: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether issue was resolved",
    )
    converted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether interaction resulted in conversion",
    )
    escalated: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether interaction was escalated",
    )

    # Additional metadata
    assigned_agent_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
        comment="Agent ID who handled interaction",
    )
    related_order_id: Mapped[str | None] = mapped_column(
        ForeignKey("orders.id"),
        nullable=True,
        comment="Related order if interaction concerns specific order",
    )
    tags: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Array of tags for categorization",
    )

    # Relationships
    journey: Mapped["Journey | None"] = relationship(
        "Journey",
        back_populates="interactions",
    )
    ticket: Mapped["Ticket | None"] = relationship(
        "Ticket",
        back_populates="interaction",
        uselist=False,
    )

    __table_args__ = (
        Index("ix_interactions_tenant_customer", "tenant_id", "customer_id"),
        Index("ix_interactions_tenant_channel", "tenant_id", "channel"),
        Index("ix_interactions_tenant_sentiment", "tenant_id", "sentiment"),
        Index("ix_interactions_tenant_created", "tenant_id", "created_at"),
        Index("ix_interactions_tenant_active", "tenant_id", "deleted_at"),
    )


class Ticket(AuditedBaseModel):
    """
    Support ticket model.
    Represents structured support requests with lifecycle tracking, SLA monitoring, and resolution history.
    """

    __tablename__ = "tickets"

    # Ticket identification
    ticket_number: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Human-readable ticket number (unique per tenant)",
    )
    customer_id: Mapped[str] = mapped_column(
        ForeignKey("customers.id"),
        nullable=False,
        index=True,
        comment="Reference to customer",
    )
    interaction_id: Mapped[str | None] = mapped_column(
        ForeignKey("interactions.id"),
        nullable=True,
        comment="Related interaction that generated ticket",
    )

    # Issue details
    issue_category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Issue category for routing and analytics",
    )
    subject: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Brief ticket subject",
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Detailed issue description",
    )

    # Status and priority
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=TicketStatus.NEW.value,
        index=True,
        comment="Current ticket status",
    )
    priority: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=TicketPriority.MEDIUM.value,
        index=True,
        comment="Ticket priority level",
    )

    # SLA tracking
    sla_response_time_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="SLA response time in minutes",
    )
    sla_resolution_time_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="SLA resolution time in minutes",
    )
    first_response_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="Timestamp of first response",
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        index=True,
        comment="When ticket was resolved",
    )
    sla_breached: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether SLA was breached",
    )

    # Reopening and escalation
    reopened_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of times ticket was reopened",
    )
    reopened_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When ticket was last reopened",
    )
    escalated: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether ticket was escalated",
    )
    escalation_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Reason for escalation if applicable",
    )

    # Assignment
    assigned_agent_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
        comment="Agent ID currently assigned to ticket",
    )
    assignment_history: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="History of agent assignments: [{agent_id, assigned_at, unassigned_at}]",
    )

    # Related resources
    related_order_id: Mapped[str | None] = mapped_column(
        ForeignKey("orders.id"),
        nullable=True,
        comment="Related order ID if applicable",
    )
    related_product_id: Mapped[str | None] = mapped_column(
        ForeignKey("products.id"),
        nullable=True,
        comment="Related product ID if applicable",
    )

    # Resolution and feedback
    root_cause: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Root cause analysis and details",
    )
    applied_handling_process: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Handling process applied with steps taken",
    )
    resolution_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="How ticket was resolved",
    )

    # Financial impact
    revenue_adjustment: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        comment="Revenue adjustment (refund, credit, etc.) related to ticket",
    )

    # Customer feedback
    customer_feedback_rating: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        default=None,
        comment="Customer satisfaction rating (1-5)",
    )
    customer_feedback_comment: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Customer feedback or comments",
    )

    # Metadata
    tags: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Array of tags for categorization",
    )
    custom_fields: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Custom field values",
    )

    # Relationships
    interaction: Mapped["Interaction | None"] = relationship(
        "Interaction",
        back_populates="ticket",
        uselist=False,
    )

    __table_args__ = (
        Index("ix_tickets_tenant_ticket_number", "tenant_id", "ticket_number"),
        Index("ix_tickets_tenant_customer", "tenant_id", "customer_id"),
        Index("ix_tickets_tenant_status", "tenant_id", "status"),
        Index("ix_tickets_tenant_priority", "tenant_id", "priority"),
        Index("ix_tickets_tenant_created", "tenant_id", "created_at"),
        Index("ix_tickets_tenant_active", "tenant_id", "deleted_at"),
        Index("ix_tickets_created_by", "created_by", "created_at"),
    )


class Journey(TenantSoftDeleteBaseModel):
    """
    Customer journey model.
    Tracks customer progression through lifecycle phases (awareness, consideration, decision, retention, loyalty).
    """

    __tablename__ = "journeys"

    # Customer reference
    customer_id: Mapped[str] = mapped_column(
        ForeignKey("customers.id"),
        nullable=False,
        index=True,
        comment="Reference to customer",
    )

    # Journey phase
    phase: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Current journey phase (awareness, consideration, decision, retention, loyalty)",
    )
    previous_phase: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Previous journey phase",
    )

    # Timing
    phase_started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        comment="When customer entered this phase",
    )
    phase_transitioned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="When customer transitioned to next phase",
    )
    time_in_phase_days: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of days spent in current phase",
    )

    # Phase progress and triggers
    progress_percentage: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=0.0,
        comment="Progress through current phase (0-100%)",
    )
    triggered_by: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="What triggered entry to this phase (action, event type, etc.)",
    )
    trigger_metadata: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Metadata about what triggered this journey state",
    )

    # Associated data
    associated_products: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Products involved in this journey phase",
    )
    associated_campaigns: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Marketing campaigns active during this phase",
    )

    # Actions taken
    actions_taken: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Array of actions taken: [{action_type, timestamp, result}]",
    )

    # Outcomes and metrics
    conversion_value: Mapped[Decimal] = mapped_column(
        Numeric(15, 2),
        nullable=False,
        default=0.0,
        comment="Revenue or value generated during this journey phase",
    )
    touchpoint_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of touchpoints in this journey phase",
    )

    # Relationships
    interactions: Mapped[list["Interaction"]] = relationship(
        "Interaction",
        back_populates="journey",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_journeys_tenant_customer", "tenant_id", "customer_id"),
        Index("ix_journeys_tenant_phase", "tenant_id", "phase"),
        Index("ix_journeys_tenant_created", "tenant_id", "created_at"),
        Index("ix_journeys_tenant_active", "tenant_id", "deleted_at"),
    )
