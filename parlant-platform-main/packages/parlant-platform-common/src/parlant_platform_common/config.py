from enum import Enum


class TenantTier(str, Enum):
    """Tenant tier levels for resource allocation and isolation."""

    TIER1 = "tier1"  # Shared resources (SME, small retail)
    TIER2 = "tier2"  # Dedicated resources (B2B, mid-size)
    TIER3 = "tier3"  # Isolated database (Enterprise, Institutional)


class TenantStatus(str, Enum):
    """Tenant account status."""

    ACTIVE = "active"
    SUSPENDED = "suspended"
    TRIAL = "trial"
    CANCELLED = "cancelled"


TENANT_ISOLATION_STRATEGIES = {
    "schema": "PostgreSQL schema-based isolation",
    "discriminator": "Tenant ID discriminator column",
}

DEFAULT_TENANT_TIER = TenantTier.TIER1


class CustomerSegment(str, Enum):
    """Customer segment types based on business model."""

    SME = "sme"  # Small & Medium Enterprises / Retail / D2C
    B2B = "b2b"  # Distributors / Agents / Wholesalers
    ENTERPRISE = "enterprise"  # E-commerce Platforms / Large Chains (B2B2C)
    INSTITUTIONAL = "institutional"  # Banks, Hospitals, Government


class CustomerStatus(str, Enum):
    """Customer lifecycle status (sales pipeline)."""

    NEW = "new"  # New customer
    QUALIFIED = "qualified"  # Qualified customer
    PROPOSAL = "proposal"  # Proposal customer
    WON = "won"  # Won customer
    LOST = "lost"  # Lost customer
    CHURNED = "churned"  # Churned customer


# Customer segment characteristics
CUSTOMER_SEGMENT_CONFIG = {
    CustomerSegment.SME: {
        "description": "Small & Medium Enterprises, Retail, D2C",
        "needs": ["automated_consulting", "quick_orders", "promotions", "24_7_care"],
        "agent_pool_size": 5,
    },
    CustomerSegment.B2B: {
        "description": "Distributors, Agents, Wholesalers",
        "needs": ["order_management", "quoting", "contracts", "discounts"],
        "agent_pool_size": 8,
    },
    CustomerSegment.ENTERPRISE: {
        "description": "E-commerce Platforms, Large Retail Chains",
        "needs": ["multi_channel", "behavioral_analysis", "campaigns", "optimization"],
        "agent_pool_size": 15,
    },
    CustomerSegment.INSTITUTIONAL: {
        "description": "Banks, Hospitals, Schools, Government",
        "needs": ["consulting", "process_guidance", "after_sales", "compliance"],
        "agent_pool_size": 10,
        "require_compliance": True,
    },
}


class OrderStatus(str, Enum):
    """Order processing status."""

    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    RETURNED = "returned"
    REFUNDED = "refunded"


class CartStatus(str, Enum):
    """Shopping cart status."""

    ACTIVE = "active"
    ABANDONED = "abandoned"
    CONVERTED = "converted"
    EXPIRED = "expired"


class PaymentMethod(str, Enum):
    """Supported payment methods."""

    CASH = "cash"
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    BANK_TRANSFER = "bank_transfer"
    E_WALLET = "e_wallet"
    COD = "cod"  # Cash on delivery


class ShippingMethod(str, Enum):
    """Supported shipping methods."""

    STANDARD = "standard"
    EXPRESS = "express"
    SAME_DAY = "same_day"
    PICKUP = "pickup"


class PaymentStatus(str, Enum):
    """Payment transaction status."""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class ShippingStatus(str, Enum):
    """Shipping status."""

    PENDING = "pending"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    FAILED = "failed"


ORDER_STATUS_TRANSITIONS = {
    OrderStatus.PENDING: [OrderStatus.CONFIRMED, OrderStatus.CANCELLED],
    OrderStatus.CONFIRMED: [OrderStatus.PROCESSING, OrderStatus.CANCELLED],
    OrderStatus.PROCESSING: [OrderStatus.SHIPPED, OrderStatus.CANCELLED],
    OrderStatus.SHIPPED: [OrderStatus.DELIVERED, OrderStatus.RETURNED],
    OrderStatus.DELIVERED: [OrderStatus.RETURNED],
    OrderStatus.RETURNED: [OrderStatus.REFUNDED],
    OrderStatus.CANCELLED: [],  # Terminal state
    OrderStatus.REFUNDED: [],  # Terminal state
}


class TicketStatus(str, Enum):
    """Support ticket status."""

    NEW = "new"
    OPEN = "open"
    PENDING = "pending"
    SOLVED = "solved"
    CLOSED = "closed"
    REOPENED = "reopened"


class TicketPriority(str, Enum):
    """Ticket priority levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class IssueCategory(str, Enum):
    """Support issue categories."""

    ORDER_INQUIRY = "order_inquiry"
    DELIVERY_ISSUE = "delivery_issue"
    PAYMENT_ISSUE = "payment_issue"
    PRODUCT_DEFECT = "product_defect"
    REFUND_REQUEST = "refund_request"
    TECHNICAL_ISSUE = "technical_issue"
    ACCOUNT_ISSUE = "account_issue"
    GENERAL_INQUIRY = "general_inquiry"
    COMPLAINT = "complaint"


class ContactChannel(str, Enum):
    """Customer contact channels."""

    CHAT = "chat"
    EMAIL = "email"
    PHONE = "phone"
    SMS = "sms"
    WHATSAPP = "whatsapp"
    FACEBOOK = "facebook"
    WEB_FORM = "web_form"


class Sentiment(str, Enum):
    """Sentiment classification for interactions."""

    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


TICKET_SLA = {
    TicketPriority.LOW: {"response_time": 240, "resolution_time": 2880},  # 4h, 48h
    TicketPriority.MEDIUM: {"response_time": 60, "resolution_time": 1440},  # 1h, 24h
    TicketPriority.HIGH: {"response_time": 30, "resolution_time": 240},  # 30m, 4h
    TicketPriority.URGENT: {"response_time": 15, "resolution_time": 60},  # 15m, 1h
}


class ProductStatus(str, Enum):
    """Product availability status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    OUT_OF_STOCK = "out_of_stock"
    DISCONTINUED = "discontinued"


class PromotionType(str, Enum):
    """Promotion program types."""

    PERCENTAGE_DISCOUNT = "percentage_discount"
    FIXED_DISCOUNT = "fixed_discount"
    BUY_X_GET_Y = "buy_x_get_y"
    FREE_SHIPPING = "free_shipping"
    BUNDLE = "bundle"
    LOYALTY_POINTS = "loyalty_points"


class ProductRelationType(str, Enum):
    """Product relationship types."""

    SIMILAR = "similar"
    FREQUENTLY_BOUGHT_TOGETHER = "frequently_bought_together"
    ALTERNATIVE = "alternative"
    ACCESSORY = "accessory"


class AgentType(str, Enum):
    """Specialized agent types."""

    SUPERVISOR = "supervisor"  # Orchestrator/routing agent
    SALES = "sales"
    CONSULTING = "consulting"
    CUSTOMER_CARE = "customer_care"


class GuidelineScope(str, Enum):
    """Guideline application scope."""

    GLOBAL = "global"  # Apply to all agents
    AGENT_TYPE = "agent_type"  # Apply to specific agent type
    JOURNEY = "journey"  # Apply within specific journey


class JourneyPhase(str, Enum):
    """Customer journey phases."""

    AWARENESS = "awareness"
    CONSIDERATION = "consideration"
    DECISION = "decision"
    RETENTION = "retention"
    LOYALTY = "loyalty"


class ToolCategory(str, Enum):
    """Tool categorization."""

    DATA_FETCHING = "data_fetching"  # Read-only operations
    ACTION = "action"  # Write operations
    AI_ML = "ai_ml"  # Intelligence tools
    EXTERNAL_API = "external_api"  # Third-party integrations


class CannedResponseCategory(str, Enum):
    """Canned response categories for compliance and risk management."""

    HIGH_RISK_RESPONSE = "high_risk_response"  # For sensitive domains
    COMPLIANCE_RESPONSE = "compliance_response"  # For regulatory compliance
    STANDARD_RESPONSE = "standard_response"  # Standard reusable responses


class AuthenticationType(str, Enum):
    """Authentication types for tool integrations."""

    API_KEY = "api_key"
    OAUTH2 = "oauth2"
    NONE = "none"


# Agent pool configuration
AGENT_POOL_CONFIG = {
    AgentType.SUPERVISOR: {"min_instances": 1, "max_instances": 5},
    AgentType.SALES: {"min_instances": 2, "max_instances": 10},
    AgentType.CONSULTING: {"min_instances": 2, "max_instances": 10},
    AgentType.CUSTOMER_CARE: {"min_instances": 3, "max_instances": 15},
}


# Table name prefixes
TABLE_PREFIX = ""  # Empty for now, can add prefix if needed

# Common field lengths
MAX_LENGTH_SHORT = 50  # Short strings (names, codes)
MAX_LENGTH_MEDIUM = 255  # Medium strings (titles, emails)
MAX_LENGTH_LONG = 1000  # Long strings (descriptions)
MAX_LENGTH_TEXT = 5000  # Long text (notes, content)

# Pagination defaults
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100

# Batch processing
DEFAULT_BATCH_SIZE = 1000
MAX_BATCH_SIZE = 10000


class ImportFileType(str, Enum):
    """Supported import file formats."""

    CSV = "csv"
    JSON = "json"
    XLSX = "xlsx"


# Import file size limits (in MB)
MAX_IMPORT_FILE_SIZE = {
    ImportFileType.CSV: 50,
    ImportFileType.JSON: 50,
    ImportFileType.XLSX: 20,
}

# Import/export date formats
DATE_FORMAT = "%Y-%m-%d"
DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"
DATETIME_FORMAT_ISO = "%Y-%m-%dT%H:%M:%S.%fZ"

# Log levels
LOG_LEVEL_DEBUG = "DEBUG"
LOG_LEVEL_INFO = "INFO"
LOG_LEVEL_WARNING = "WARNING"
LOG_LEVEL_ERROR = "ERROR"
LOG_LEVEL_CRITICAL = "CRITICAL"

# Metrics prefixes
METRICS_PREFIX = "parlant_platform"

# Trace sample rates by environment
TRACE_SAMPLE_RATES = {
    "development": 1.0,  # 100% in dev
    "staging": 0.5,  # 50% in staging
    "production": 0.1,  # 10% in production
}

# Cache TTL (in seconds)
CACHE_TTL_SHORT = 60  # 1 minute
CACHE_TTL_MEDIUM = 300  # 5 minutes
CACHE_TTL_LONG = 3600  # 1 hour
CACHE_TTL_VERY_LONG = 86400  # 24 hours

# Cache key prefixes
CACHE_KEY_TENANT = "tenant"
CACHE_KEY_CUSTOMER = "customer"
CACHE_KEY_PRODUCT = "product"
CACHE_KEY_PROMOTION = "promotion"
CACHE_KEY_GUIDELINE = "guideline"
CACHE_KEY_SESSION = "session"


# Rate limits per tenant tier (requests per minute)
RATE_LIMIT_BY_TIER = {
    TenantTier.TIER1: 60,  # Shared: 60 req/min
    TenantTier.TIER2: 300,  # Dedicated: 300 req/min
    TenantTier.TIER3: 1000,  # Isolated: 1000 req/min
}

# Rate limit windows (in seconds)
RATE_LIMIT_WINDOW = 60  # 1 minute


# Password requirements
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
PASSWORD_REQUIRE_UPPERCASE = True
PASSWORD_REQUIRE_LOWERCASE = True
PASSWORD_REQUIRE_DIGIT = True
PASSWORD_REQUIRE_SPECIAL = True

# Account lockout
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15

# JWT configuration
JWT_ALGORITHM_DEFAULT = "HS256"
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 30
JWT_REFRESH_TOKEN_EXPIRE_DAYS = 7
