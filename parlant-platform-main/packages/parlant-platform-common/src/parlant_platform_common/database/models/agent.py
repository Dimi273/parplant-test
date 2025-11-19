# pylint: disable=too-many-ancestors, duplicate-code
"""Agent behavior and configuration models."""

from parlant_platform_common.config import AuthenticationType, GuidelineScope
from parlant_platform_common.database.base import AuditedBaseModel
from sqlalchemy import Boolean, ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship


class Guideline(AuditedBaseModel):
    """
    Agent behavior guideline model.
    Defines rules, policies, and behavior constraints for agents at global, agent-type, or journey scope.
    """

    __tablename__ = "guidelines"

    # Identification
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        comment="Guideline name",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Detailed guideline description",
    )

    # Scope
    scope: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        default=GuidelineScope.GLOBAL.value,
        comment="Scope of application (global, agent_type, journey)",
    )
    agent_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Agent type if scope is agent_type",
    )
    journey_phase: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Journey phase if scope is journey",
    )

    # Hierarchy
    parent_guideline_id: Mapped[str | None] = mapped_column(
        ForeignKey("guidelines.id"),
        nullable=True,
        comment="Parent guideline for hierarchical guidelines",
    )

    # Guideline rules and policies
    rules: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default={},
        comment="Array of rules: [{condition, action, priority, applies_to}]",
    )
    policies: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Policy definitions and constraints",
    )
    constraints: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Behavioral constraints (tone, style, restrictions, etc.)",
    )

    # Compliance and risk management
    compliance_required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether this guideline enforces compliance",
    )
    high_risk: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether this guideline applies to high-risk operations",
    )
    requires_human_review: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether responses must be reviewed by human",
    )

    # Status
    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
        comment="Whether guideline is active",
    )
    priority: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
        comment="Priority for rule application (higher = applied first)",
    )

    # Relationships
    canned_responses: Mapped[list["CannedResponse"]] = relationship(
        "CannedResponse",
        back_populates="guideline",
        cascade="all, delete-orphan",
    )
    child_guidelines: Mapped[list["Guideline"]] = relationship(
        "Guideline",
        remote_side=[parent_guideline_id],
        backref="parent_guideline",
    )

    __table_args__ = (
        Index("ix_guidelines_tenant_scope", "tenant_id", "scope"),
        Index("ix_guidelines_tenant_agent_type", "tenant_id", "agent_type"),
        Index("ix_guidelines_tenant_active", "tenant_id", "active"),
        Index("ix_guidelines_tenant_active_deleted", "tenant_id", "deleted_at"),
        Index("ix_guidelines_tenant_created", "tenant_id", "created_at"),
        Index("ix_guidelines_created_by", "created_by", "created_at"),
    )


class CannedResponse(AuditedBaseModel):
    """
    Canned response template model.
    Pre-written responses for high-risk domains and compliance scenarios.
    Supports template variables for dynamic content.
    """

    __tablename__ = "canned_responses"

    # Reference to guideline
    guideline_id: Mapped[str] = mapped_column(
        ForeignKey("guidelines.id"),
        nullable=False,
        index=True,
        comment="Associated guideline",
    )

    # Identification
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Canned response name",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Description of when to use this response",
    )

    # Response category
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Response category (high_risk_response, compliance_response, standard_response)",
    )

    # Trigger and conditions
    trigger_keywords: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Keywords that trigger this response",
    )
    trigger_conditions: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Conditions that must be met to use response",
    )

    # Response template
    response_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Response template with {{variable}} placeholders",
    )
    response_variables: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Array of variable definitions: [{name, type, required, default_value}]",
    )

    # Metadata
    language: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="en",
        comment="Response language (ISO 639-1)",
    )
    tone: Mapped[str] = mapped_column(
        String(50),
        nullable=True,
        comment="Intended tone (formal, friendly, apologetic, etc.)",
    )

    # Status and versioning
    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
        comment="Whether response is currently active",
    )
    version: Mapped[int] = mapped_column(
        default=1,
        nullable=False,
        comment="Response version for tracking changes",
    )
    usage_count: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
        comment="Number of times this response has been used",
    )

    # Relationships
    guideline: Mapped[Guideline] = relationship(
        "Guideline",
        back_populates="canned_responses",
    )

    __table_args__ = (
        Index("ix_canned_responses_tenant_guideline", "tenant_id", "guideline_id"),
        Index("ix_canned_responses_tenant_category", "tenant_id", "category"),
        Index("ix_canned_responses_tenant_active", "tenant_id", "active"),
        Index("ix_canned_responses_tenant_active_deleted", "tenant_id", "deleted_at"),
        Index("ix_canned_responses_tenant_created", "tenant_id", "created_at"),
        Index("ix_canned_responses_created_by", "created_by", "created_at"),
    )


class Tool(AuditedBaseModel):
    """
    Agent tool definition model.
    Represents actions agents can perform: data fetching, actions, AI/ML operations, external API calls.
    """

    __tablename__ = "tools"

    # Tool identification
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        comment="Tool name",
    )
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Detailed tool description and use cases",
    )
    display_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="User-friendly display name",
    )

    # Tool categorization
    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Tool category (data_fetching, action, ai_ml, external_api)",
    )

    # I/O specifications
    input_schema: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default={},
        comment="JSON schema for input parameters",
    )
    output_schema: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default={},
        comment="JSON schema for output/return value",
    )

    # Integration details
    integration_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Integration type (api, function, webhook, etc.)",
    )
    integration_endpoint: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
        comment="Endpoint URL or internal function reference",
    )
    integration_method: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="HTTP method (GET, POST, etc.) for API tools",
    )
    integration_timeout_seconds: Mapped[int] = mapped_column(
        default=30,
        nullable=False,
        comment="Timeout for tool execution",
    )

    # Authentication
    authentication_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=AuthenticationType.NONE.value,
        comment="Authentication type (api_key, oauth2, none)",
    )
    authentication_config: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Authentication configuration (securely stored)",
    )
    requires_tenant_context: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        comment="Whether tool requires tenant context scoping",
    )

    # Capabilities and constraints
    data_access_level: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="read",
        comment="Data access level (read, write, admin)",
    )
    requires_approval: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether tool execution requires human approval",
    )
    rate_limit_per_minute: Mapped[int | None] = mapped_column(
        nullable=True,
        default=None,
        comment="Rate limit (requests per minute)",
    )
    batch_capable: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether tool supports batch operations",
    )
    idempotent: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether tool execution is idempotent",
    )

    # Scoping and access control
    allowed_agent_types: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Array of agent types allowed to use this tool",
    )
    allowed_data_sources: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Data sources this tool can access",
    )

    # Status and versioning
    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
        comment="Whether tool is active and available",
    )
    version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="1.0",
        comment="Tool API version",
    )
    deprecated: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether tool is deprecated",
    )

    # Usage metrics
    total_calls: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
        comment="Total times this tool has been called",
    )
    successful_calls: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
        comment="Number of successful executions",
    )
    failed_calls: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
        comment="Number of failed executions",
    )
    average_execution_time_ms: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
        comment="Average execution time in milliseconds",
    )

    # Documentation and support
    documentation_url: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
        comment="URL to tool documentation",
    )
    example_usage: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Example usage patterns and responses",
    )
    error_handling: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="Common error codes and handling strategies",
    )

    __table_args__ = (
        Index("ix_tools_tenant_category", "tenant_id", "category"),
        Index("ix_tools_tenant_active", "tenant_id", "active"),
        Index("ix_tools_tenant_name", "tenant_id", "name"),
        Index("ix_tools_tenant_active_deleted", "tenant_id", "deleted_at"),
        Index("ix_tools_tenant_created", "tenant_id", "created_at"),
        Index("ix_tools_created_by", "created_by", "created_at"),
    )
