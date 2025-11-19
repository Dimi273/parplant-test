# pylint: disable=unused-import, duplicate-code
"""Database models for the Parlant Platform."""

# Product domain
# Agent domain
from parlant_platform_common.database.models.agent import (
    CannedResponse,
    Guideline,
    Tool,
)

# Conversation domain
from parlant_platform_common.database.models.conversation import (
    Conversation,
    ConversationMessage,
    ConversationStatus,
    MessageRole,
)

# Customer domain
from parlant_platform_common.database.models.customer import Customer, CustomerTier

# Interaction domain
from parlant_platform_common.database.models.interaction import (
    Interaction,
    Journey,
    Ticket,
)

# Policy document domain
from parlant_platform_common.database.models.policy_document import (
    PolicyDocument,
    PolicyDocumentChunk,
)

# Order domain
from parlant_platform_common.database.models.order import (
    Cart,
    Order,
    OrderItem,
    Payment,
    Shipping,
)
from parlant_platform_common.database.models.product import (
    Product,
    ProductRelation,
    Promotion,
)

__all__ = [
    # Product models
    "Product",
    "ProductRelation",
    "Promotion",
    # Conversation models
    "Conversation",
    "ConversationMessage",
    "ConversationStatus",
    "MessageRole",
    # Customer models
    "Customer",
    "CustomerTier",
    # Order models
    "Order",
    "OrderItem",
    "Payment",
    "Shipping",
    "Cart",
    # Interaction models
    "Interaction",
    "Ticket",
    "Journey",
    # Agent models
    "Guideline",
    "CannedResponse",
    "Tool",
    # Policy document models
    "PolicyDocument",
    "PolicyDocumentChunk",
]
