"""API routers for CRM service."""

from crm_service.api.carts import router as carts_router
from crm_service.api.customers import router as customers_router
from crm_service.api.interactions import router as interactions_router
from crm_service.api.journey import router as journey_router
from crm_service.api.orders import router as orders_router
from crm_service.api.policy_documents import router as policy_documents_router
from crm_service.api.products import router as products_router
from crm_service.api.promotions import router as promotions_router
from crm_service.api.tickets import router as tickets_router

__all__ = [
    "customers_router",
    "orders_router",
    "interactions_router",
    "tickets_router",
    "carts_router",
    "journey_router",
    "products_router",
    "promotions_router",
    "policy_documents_router",
]
