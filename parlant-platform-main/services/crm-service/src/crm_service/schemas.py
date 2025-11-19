"""Pydantic schemas for CRM service requests and responses."""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


# Product Schemas
class ProductCreate(BaseModel):
    """Request schema for creating a product."""

    sku: str = Field(..., min_length=1, max_length=100)
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    category: str = Field(..., min_length=1, max_length=100)
    price: Decimal = Field(..., gt=0)
    currency: str = Field(default="USD", max_length=3)
    stock_quantity: int = Field(default=0, ge=0)
    stock_warning_level: int = Field(default=10, ge=0)
    status: str = Field(default="ACTIVE", max_length=50)
    classifications: Optional[dict] = None
    warranty_period_days: Optional[int] = None
    return_policy_days: Optional[int] = None
    shipping_methods: Optional[dict] = None
    payment_methods: Optional[dict] = None


class ProductUpdate(BaseModel):
    """Request schema for updating a product."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    category: Optional[str] = Field(None, min_length=1, max_length=100)
    price: Optional[Decimal] = Field(None, gt=0)
    currency: Optional[str] = Field(None, max_length=3)
    stock_quantity: Optional[int] = Field(None, ge=0)
    stock_warning_level: Optional[int] = Field(None, ge=0)
    status: Optional[str] = Field(None, max_length=50)
    classifications: Optional[dict] = None
    warranty_period_days: Optional[int] = None
    return_policy_days: Optional[int] = None
    shipping_methods: Optional[dict] = None
    payment_methods: Optional[dict] = None


class ProductResponse(BaseModel):
    """Response schema for product."""

    id: UUID
    tenant_id: UUID
    sku: str
    name: str
    description: Optional[str]
    category: str
    price: Decimal
    currency: str
    stock_quantity: int
    stock_warning_level: int
    status: str
    classifications: Optional[dict]
    warranty_period_days: Optional[int]
    return_policy_days: Optional[int]
    shipping_methods: Optional[dict]
    payment_methods: Optional[dict]
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


# Promotion Schemas
class PromotionCreate(BaseModel):
    """Request schema for creating a promotion."""

    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    promotion_type: str = Field(..., min_length=1, max_length=50)
    discount_value: Decimal = Field(..., gt=0)
    discount_type: str = Field(..., min_length=1, max_length=50)
    participating_products: Optional[dict] = None
    minimum_order_value: Optional[Decimal] = Field(None, ge=0)
    maximum_discount: Optional[Decimal] = Field(None, gt=0)
    start_date: datetime
    end_date: datetime
    max_usage_limit: Optional[int] = Field(None, ge=1)
    max_usage_per_customer: Optional[int] = Field(None, ge=1)
    combinable_with_other_promotions: bool = Field(default=False)
    combinable_promotions: Optional[dict] = None
    active: bool = Field(default=True)

    @field_validator("end_date")
    @classmethod
    def validate_end_date(cls, v: datetime, info) -> datetime:
        """Validate that end_date is after start_date."""
        if "start_date" in info.data and v <= info.data["start_date"]:
            raise ValueError("end_date must be after start_date")
        return v


class PromotionUpdate(BaseModel):
    """Request schema for updating a promotion."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    promotion_type: Optional[str] = Field(None, min_length=1, max_length=50)
    discount_value: Optional[Decimal] = Field(None, gt=0)
    discount_type: Optional[str] = Field(None, min_length=1, max_length=50)
    participating_products: Optional[dict] = None
    minimum_order_value: Optional[Decimal] = Field(None, ge=0)
    maximum_discount: Optional[Decimal] = Field(None, gt=0)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    max_usage_limit: Optional[int] = Field(None, ge=1)
    max_usage_per_customer: Optional[int] = Field(None, ge=1)
    combinable_with_other_promotions: Optional[bool] = None
    combinable_promotions: Optional[dict] = None
    active: Optional[bool] = None

    @field_validator("end_date")
    @classmethod
    def validate_end_date(cls, v: datetime, info) -> datetime:
        """Validate that end_date is after start_date if both provided."""
        if v is not None and "start_date" in info.data and info.data["start_date"]:
            if v <= info.data["start_date"]:
                raise ValueError("end_date must be after start_date")
        return v


class PromotionResponse(BaseModel):
    """Response schema for promotion."""

    id: UUID
    tenant_id: UUID
    name: str
    description: Optional[str]
    promotion_type: str
    discount_value: Decimal
    discount_type: str
    participating_products: Optional[dict]
    minimum_order_value: Optional[Decimal]
    maximum_discount: Optional[Decimal]
    start_date: datetime
    end_date: datetime
    max_usage_limit: Optional[int]
    max_usage_per_customer: Optional[int]
    combinable_with_other_promotions: bool
    combinable_promotions: Optional[dict]
    active: bool
    usage_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


class PromotionValidationResponse(BaseModel):
    """Response schema for promotion validation."""

    is_valid: bool
    reason: Optional[str] = None


class PromotionUsageResponse(BaseModel):
    """Response schema for promotion usage validation."""

    can_use: bool
    reason: Optional[str] = None
    remaining_uses: Optional[int] = None
    remaining_customer_uses: Optional[int] = None


# Customer Schemas
class CustomerCreate(BaseModel):
    """Request schema for creating a customer."""

    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    customer_type: str = Field(default="INDIVIDUAL", max_length=50)
    segment: Optional[str] = None
    location: Optional[str] = None
    company_name: Optional[str] = None
    industry: Optional[str] = None


class CustomerUpdate(BaseModel):
    """Request schema for updating a customer."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    customer_type: Optional[str] = Field(None, max_length=50)
    segment: Optional[str] = None
    status: Optional[str] = None
    location: Optional[str] = None
    company_name: Optional[str] = None
    industry: Optional[str] = None


class CustomerResponse(BaseModel):
    """Response schema for customer."""

    id: UUID
    tenant_id: UUID
    name: str
    email: str
    phone: Optional[str]
    customer_type: str
    status: str
    segment: Optional[str]
    location: Optional[str]
    company_name: Optional[str]
    industry: Optional[str]
    ranking_score: float = 0.0
    conversion_likelihood: float = 0.0
    churn_risk: float = 0.0
    total_interactions: int = 0
    total_orders: int = 0
    total_revenue: float = 0.0
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


# Order Schemas
class OrderItemCreate(BaseModel):
    """Request schema for creating an order item."""

    product_id: UUID
    quantity: int = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)
    discount_amount: Optional[float] = Field(None, ge=0)


class OrderCreate(BaseModel):
    """Request schema for creating an order."""

    customer_id: UUID
    items: list[OrderItemCreate] = Field(..., min_items=1)
    shipping_address: str
    billing_address: Optional[str] = None
    notes: Optional[str] = None


class OrderUpdate(BaseModel):
    """Request schema for updating an order."""

    status: Optional[str] = None
    shipping_address: Optional[str] = None
    billing_address: Optional[str] = None
    notes: Optional[str] = None


class OrderItemResponse(BaseModel):
    """Response schema for order item."""

    id: UUID
    order_id: UUID
    product_id: UUID
    quantity: int
    unit_price: float
    discount_amount: float = 0.0
    total_price: float

    class Config:
        """Pydantic config."""

        from_attributes = True


class OrderResponse(BaseModel):
    """Response schema for order."""

    id: UUID
    tenant_id: UUID
    customer_id: UUID
    status: str
    total_amount: float
    shipping_address: str
    billing_address: Optional[str]
    notes: Optional[str]
    items: list[OrderItemResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


# Interaction Schemas
class InteractionCreate(BaseModel):
    """Request schema for creating an interaction."""

    customer_id: UUID
    channel: str = Field(..., max_length=50)
    interaction_type: str = Field(..., max_length=50)
    content: str
    duration_seconds: Optional[int] = Field(None, ge=0)
    metadata: Optional[dict] = None


class InteractionResponse(BaseModel):
    """Response schema for interaction."""

    id: UUID
    tenant_id: UUID
    customer_id: UUID
    channel: str
    interaction_type: str
    content: str
    sentiment: Optional[str] = None
    sentiment_score: Optional[float] = None
    duration_seconds: Optional[int]
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


# Ticket Schemas
class TicketCreate(BaseModel):
    """Request schema for creating a ticket."""

    customer_id: UUID
    title: str = Field(..., min_length=1, max_length=255)
    description: str
    priority: str = Field(default="MEDIUM", max_length=50)
    category: Optional[str] = None
    assigned_to: Optional[UUID] = None


class TicketUpdate(BaseModel):
    """Request schema for updating a ticket."""

    status: Optional[str] = None
    priority: Optional[str] = None
    description: Optional[str] = None
    assigned_to: Optional[UUID] = None
    resolution_notes: Optional[str] = None


class TicketResponse(BaseModel):
    """Response schema for ticket."""

    id: UUID
    tenant_id: UUID
    customer_id: UUID
    title: str
    description: str
    status: str
    priority: str
    category: Optional[str]
    assigned_to: Optional[UUID]
    resolution_notes: Optional[str]
    sla_response_deadline: Optional[datetime]
    sla_resolution_deadline: Optional[datetime]
    responded_at: Optional[datetime]
    resolved_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


class TicketSLAResponse(BaseModel):
    """Response schema for ticket SLA metrics."""

    ticket_id: UUID
    status: str
    priority: str
    response_deadline: Optional[datetime]
    resolution_deadline: Optional[datetime]
    responded_at: Optional[datetime]
    resolved_at: Optional[datetime]
    response_time_hours: Optional[float]
    resolution_time_hours: Optional[float]
    response_sla_met: Optional[bool]
    resolution_sla_met: Optional[bool]


# Cart Schemas
class CartItemCreate(BaseModel):
    """Request schema for creating a cart item."""

    product_id: UUID
    quantity: int = Field(..., gt=0)


class CartCreate(BaseModel):
    """Request schema for creating a cart."""

    customer_id: UUID
    items: Optional[list[CartItemCreate]] = None


class CartUpdate(BaseModel):
    """Request schema for updating a cart."""

    items: list[CartItemCreate] = Field(..., min_items=1)


class CartItemResponse(BaseModel):
    """Response schema for cart item."""

    product_id: UUID
    quantity: int
    unit_price: float
    total_price: float

    class Config:
        """Pydantic config."""

        from_attributes = True


class CartResponse(BaseModel):
    """Response schema for cart."""

    id: UUID
    tenant_id: UUID
    customer_id: UUID
    items: list[CartItemResponse] = []
    total_items: int = 0
    total_price: float = 0.0
    abandoned_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


class CartCheckoutRequest(BaseModel):
    """Request schema for cart checkout."""

    shipping_address: str
    billing_address: Optional[str] = None
    notes: Optional[str] = None


# Journey Schemas
class JourneyPhaseResponse(BaseModel):
    """Response schema for journey phase."""

    phase: str
    entered_at: Optional[datetime]
    last_activity_at: Optional[datetime]
    days_in_phase: Optional[int]


class JourneyResponse(BaseModel):
    """Response schema for customer journey."""

    customer_id: UUID
    tenant_id: UUID
    current_phase: str
    phases: list[JourneyPhaseResponse] = []
    total_interactions: int = 0
    total_purchases: int = 0
    estimated_lifetime_value: float = 0.0
    next_recommended_action: Optional[str] = None
    updated_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


# Analytics Schemas
class CustomerSegmentAnalytics(BaseModel):
    """Response schema for customer segment analytics."""

    segment: str
    customer_count: int
    total_revenue: float
    average_order_value: float
    average_customer_lifetime_value: float
    churn_rate: float
    conversion_rate: float


class RevenueAnalytics(BaseModel):
    """Response schema for revenue analytics."""

    period: str
    total_revenue: float
    total_orders: int
    average_order_value: float
    growth_rate: Optional[float]


class ChurnRiskAnalytics(BaseModel):
    """Response schema for churn risk analytics."""

    high_risk_customers: int
    medium_risk_customers: int
    low_risk_customers: int
    total_customers: int
    average_churn_score: float


class ConversionAnalytics(BaseModel):
    """Response schema for conversion analytics."""

    period: str
    total_interactions: int
    total_conversions: int
    conversion_rate: float
    average_conversion_value: float


# Error Schemas
class ErrorResponse(BaseModel):
    """Response schema for errors."""

    detail: str
    error_code: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# Pagination Schemas
class PaginationParams(BaseModel):
    """Request schema for pagination parameters."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class PaginatedResponse(BaseModel):
    """Response schema for paginated results."""

    items: list
    page: int
    page_size: int
    total_items: int
    total_pages: int
    has_next: bool
    has_previous: bool


# Policy Document Schemas
class PolicyDocumentUploadResponse(BaseModel):
    """Response schema for policy document upload."""

    document_id: UUID
    filename: str
    document_type: str
    file_size: int
    processing_status: str
    message: str
    uploaded_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


class PolicyDocumentSearchRequest(BaseModel):
    """Request schema for searching policy documents."""

    query: str = Field(..., min_length=1, max_length=1000)
    k: int = Field(default=5, ge=1, le=50)
    document_type: Optional[str] = Field(None, max_length=50)


class PolicyDocumentSearchResult(BaseModel):
    """Single search result schema."""

    document_id: UUID
    filename: str
    document_type: str
    chunk_text: str
    chunk_index: int
    similarity_score: float
    metadata: Optional[dict] = None


class PolicyDocumentSearchResponse(BaseModel):
    """Response schema for search results."""

    results: list[PolicyDocumentSearchResult]
    query: str
    total_results: int


class PolicyDocumentResponse(BaseModel):
    """Response schema for policy document."""

    id: UUID
    tenant_id: str
    filename: str
    file_path: str
    file_size: int
    document_type: str
    total_chunks: int
    uploaded_at: datetime
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic config."""

        from_attributes = True


class PolicyDocumentListResponse(BaseModel):
    """Response schema for listing policy documents."""

    documents: list[PolicyDocumentResponse]
    total: int


class PolicyDocumentStatusResponse(BaseModel):
    """Response schema for document processing status."""

    document_id: UUID
    processing_status: str
    progress_percentage: int
    total_chunks: int
    error_message: Optional[str] = None
    processing_time_seconds: Optional[float] = None
