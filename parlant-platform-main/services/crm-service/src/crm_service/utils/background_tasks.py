"""Background task utilities with proper session management."""

from typing import Any, Callable
from uuid import UUID

from parlant_platform_common.database import get_session, set_tenant_context
from sqlalchemy.ext.asyncio import AsyncSession


async def run_with_new_session(
    task_func: Callable,
    tenant_id: str,
    *args: Any,
    **kwargs: Any,
) -> None:
    """
    Execute background task with a fresh database session.

    This wrapper creates a new database session for background tasks to avoid
    "Session is closed" errors when the original request session closes.

    Args:
        task_func: Async function to execute (must accept session as first param)
        tenant_id: Tenant ID for session context
        *args: Positional arguments for task_func
        **kwargs: Keyword arguments for task_func

    Raises:
        Exception: If task execution fails

    Example:
        background_tasks.add_task(
            run_with_new_session,
            service.process_document_background,
            tenant_id,
            document_id,
        )
    """
    async with get_session() as session:
        await set_tenant_context(session, tenant_id)
        await task_func(session, *args, **kwargs)


async def process_policy_document_background_wrapper(
    document_id: UUID,
    tenant_id: str,
) -> None:
    """
    Background wrapper for policy document processing with independent session.

    Creates a new database session and PolicyDocumentService instance to process
    the uploaded document asynchronously without dependency on request session.

    Args:
        document_id: Document UUID to process
        tenant_id: Tenant ID for multi-tenancy

    Note:
        This is a standalone function (not a method) so it can be called
        by FastAPI BackgroundTasks after the request session has closed.
    """
    from crm_service.services.policy_document_service import PolicyDocumentService

    async with get_session() as session:
        await set_tenant_context(session, tenant_id)
        service = PolicyDocumentService(session, tenant_id)
        await service.process_document_background(document_id)
