# pylint: disable=too-many-ancestors, duplicate-code
"""Conversation models for agent-customer interactions."""

from datetime import datetime
from enum import Enum

from parlant_platform_common.database.base import TenantSoftDeleteBaseModel
from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship


class MessageRole(str, Enum):
    """Role of the message sender."""

    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"


class ConversationStatus(str, Enum):
    """Status of a conversation."""

    ACTIVE = "active"
    CLOSED = "closed"
    ARCHIVED = "archived"
    ESCALATED = "escalated"


class Conversation(TenantSoftDeleteBaseModel):
    """
    Conversation model.
    Represents a conversation session between a customer and an agent.
    """

    __tablename__ = "conversations"

    # Participants
    customer_id: Mapped[str] = mapped_column(
        ForeignKey("customers.id"),
        nullable=False,
        comment="Customer ID",
    )
    agent_id: Mapped[str | None] = mapped_column(
        ForeignKey("agents.id"),
        nullable=True,
        comment="Agent ID (NULL for agent-less conversations)",
    )

    # Agent metadata
    agent_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Type of agent (sales, support, consulting, etc.)",
    )
    agent_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Display name of agent",
    )

    # Conversation metadata
    channel: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="chat",
        comment="Channel (chat, email, sms, voice, etc.)",
    )
    status: Mapped[str] = mapped_column(
        SQLEnum(ConversationStatus),
        nullable=False,
        default=ConversationStatus.ACTIVE.value,
        index=True,
        comment="Conversation status",
    )

    # Topic and context
    topic: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Main topic or subject of conversation",
    )
    intent: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Detected customer intent (purchase, support, inquiry, etc.)",
    )
    journey_phase: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Customer journey phase (awareness, consideration, decision, etc.)",
    )

    # Conversation tracking
    message_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total number of messages",
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        comment="When conversation started",
    )
    last_message_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When last message was sent",
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When conversation was closed",
    )

    # Sentiment and quality
    sentiment: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Overall sentiment (positive, negative, neutral)",
    )
    satisfaction_score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Customer satisfaction score (1-5)",
    )
    feedback: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Customer feedback on conversation",
    )

    # Escalation and handoff
    escalated: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether conversation was escalated",
    )
    escalated_to: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Department or agent escalated to",
    )
    escalation_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Reason for escalation",
    )

    # Metadata and context
    conversation_metadata: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Additional context (browser info, location, device, etc.)",
    )
    tags: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Tags for categorization (urgent, follow-up, vip, etc.)",
    )

    # Relationships
    messages: Mapped[list["ConversationMessage"]] = relationship(
        "ConversationMessage",
        back_populates="conversation",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_conversations_tenant_customer", "tenant_id", "customer_id"),
        Index("ix_conversations_tenant_agent", "tenant_id", "agent_id"),
        Index("ix_conversations_tenant_status", "tenant_id", "status"),
        Index("ix_conversations_tenant_started", "tenant_id", "started_at"),
        Index("ix_conversations_tenant_active", "tenant_id", "deleted_at"),
    )


class ConversationMessage(TenantSoftDeleteBaseModel):
    """
    Conversation message model.
    Represents individual messages within a conversation.
    """

    __tablename__ = "conversation_messages"

    # References
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("conversations.id"),
        nullable=False,
        comment="Conversation ID",
    )

    # Message content
    role: Mapped[str] = mapped_column(
        SQLEnum(MessageRole),
        nullable=False,
        comment="Role of message sender (user, agent, system)",
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Message content",
    )

    # Message metadata
    message_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="text",
        comment="Type of message (text, image, action, system, etc.)",
    )
    sequence: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Message sequence number in conversation",
    )

    # Sentiment and analysis
    sentiment: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Sentiment of message (positive, negative, neutral)",
    )
    sentiment_score: Mapped[float | None] = mapped_column(
        nullable=True,
        comment="Sentiment score (-1 to 1)",
    )
    intent: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Detected intent from this message",
    )

    # AI/Agent processing
    is_ai_generated: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether message was generated by AI",
    )
    model_used: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="AI model used to generate message",
    )
    processing_time_ms: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Time taken to process/generate message",
    )

    # Context and actions
    actions_triggered: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Actions triggered by this message (tool calls, transitions, etc.)",
    )
    context: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Message context (mentions, references, variables, etc.)",
    )

    # Quality and feedback
    flagged: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether message was flagged for review",
    )
    flag_reason: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Reason for flagging",
    )

    # Relationships
    conversation: Mapped["Conversation"] = relationship(
        "Conversation",
        back_populates="messages",
    )

    __table_args__ = (
        Index("ix_conversation_messages_tenant_conversation", "tenant_id", "conversation_id"),
        Index("ix_conversation_messages_tenant_role", "tenant_id", "role"),
        Index("ix_conversation_messages_tenant_sequence", "tenant_id", "conversation_id", "sequence"),
        Index("ix_conversation_messages_tenant_created", "tenant_id", "created_at"),
        Index("ix_conversation_messages_tenant_active", "tenant_id", "deleted_at"),
    )
