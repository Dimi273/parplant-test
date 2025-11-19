# pylint: disable=too-many-positional-arguments
"""Policy document API endpoints for PDF upload and vector search."""

from uuid import UUID

from crm_service.api.dependencies import require_tenant_auth
from crm_service.schemas import (
    PolicyDocumentListResponse,
    PolicyDocumentResponse,
    PolicyDocumentSearchRequest,
    PolicyDocumentSearchResponse,
    PolicyDocumentStatusResponse,
    PolicyDocumentUploadResponse,
)
from crm_service.services.policy_document_service import PolicyDocumentService
from crm_service.utils.background_tasks import process_policy_document_background_wrapper
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
)
from fastapi import status as fastapi_status
from parlant_platform_common.database import get_tenant_session
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/policy-documents", tags=["policy-documents"])


@router.post(
    "/upload",
    response_model=PolicyDocumentUploadResponse,
    status_code=fastapi_status.HTTP_201_CREATED,
)
async def upload_policy_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="PDF file to upload"),
    document_type: str = Form(
        ...,
        description="Policy type (PURCHASE_POLICY, RETURN_POLICY, EXCHANGE_POLICY)",
    ),
    session: AsyncSession = Depends(get_tenant_session),
    tenant_id: str = Depends(require_tenant_auth),
) -> PolicyDocumentUploadResponse:
    """
    Upload policy document PDF for OCR and vector indexing.

    Process:
        1. Validate PDF file (size, format)
        2. Save file to storage (async)
        3. Create document record with PENDING status
        4. Return immediately
        5. Process in background (OCR + embedding + indexing)

    Args:
        background_tasks: FastAPI background tasks
        file: PDF file (max 50MB)
        document_type: Type of policy document
        session: Database session with tenant context
        tenant_id: Authenticated tenant ID

    Returns:
        Upload response with PENDING status

    Raises:
        HTTPException: If upload fails
    """
    try:
        service = PolicyDocumentService(session, tenant_id)
        response = await service.upload_policy_document(
            file=file,
            document_type=document_type,
        )

        # Add background task for processing with independent session
        background_tasks.add_task(
            process_policy_document_background_wrapper,
            response.document_id,
            tenant_id,
        )

        return response

    except ValueError as e:
        raise HTTPException(
            status_code=fastapi_status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e

    except Exception as e:
        raise HTTPException(
            status_code=fastapi_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload document: {str(e)}",
        ) from e


@router.get(
    "/{document_id}/status",
    response_model=PolicyDocumentStatusResponse,
)
async def get_document_status(
    document_id: UUID,
    session: AsyncSession = Depends(get_tenant_session),
    tenant_id: str = Depends(require_tenant_auth),
) -> PolicyDocumentStatusResponse:
    """
    Get processing status of uploaded document.

    Args:
        document_id: Document UUID
        session: Database session with tenant context
        tenant_id: Authenticated tenant ID

    Returns:
        Status response with progress information

    Raises:
        HTTPException: If document not found
    """
    try:
        service = PolicyDocumentService(session, tenant_id)
        status = await service.get_document_status(document_id)
        return status

    except ValueError as e:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e

    except Exception as e:
        raise HTTPException(
            status_code=fastapi_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get status: {str(e)}",
        ) from e


@router.post("/search", response_model=PolicyDocumentSearchResponse)
async def search_policy_documents(
    request: PolicyDocumentSearchRequest,
    session: AsyncSession = Depends(get_tenant_session),
    tenant_id: str = Depends(require_tenant_auth),
) -> PolicyDocumentSearchResponse:
    """
    Search policy documents using semantic similarity.

    Uses vector search (pgvector) to find chunks most similar to query.

    Args:
        request: Search request with query, k, and optional document_type filter
        session: Database session with tenant context
        tenant_id: Authenticated tenant ID

    Returns:
        Search response with top K matching chunks

    Raises:
        HTTPException: If search fails
    """
    try:
        service = PolicyDocumentService(session, tenant_id)
        response = await service.search_policy_documents(request)
        return response

    except ValueError as e:
        raise HTTPException(
            status_code=fastapi_status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e

    except Exception as e:
        raise HTTPException(
            status_code=fastapi_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}",
        ) from e


@router.get("/{document_id}", response_model=PolicyDocumentResponse)
async def get_policy_document(
    document_id: UUID,
    session: AsyncSession = Depends(get_tenant_session),
    tenant_id: str = Depends(require_tenant_auth),
) -> PolicyDocumentResponse:
    """
    Get policy document by ID.

    Args:
        document_id: Document UUID
        session: Database session with tenant context
        tenant_id: Authenticated tenant ID

    Returns:
        Policy document response

    Raises:
        HTTPException: If document not found
    """
    service = PolicyDocumentService(session, tenant_id)
    document = await service.get_policy_document(document_id)

    if not document:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Policy document {document_id} not found",
        )

    return document


@router.get("/", response_model=PolicyDocumentListResponse)
async def list_policy_documents(
    skip: int = Query(default=0, ge=0, description="Number of records to skip"),
    limit: int = Query(
        default=100, ge=1, le=1000, description="Number of records to return"
    ),
    document_type: str | None = Query(
        default=None,
        description="Filter by document type (PURCHASE_POLICY, RETURN_POLICY, EXCHANGE_POLICY)",
    ),
    session: AsyncSession = Depends(get_tenant_session),
    tenant_id: str = Depends(require_tenant_auth),
) -> PolicyDocumentListResponse:
    """
    List all policy documents for current tenant.

    Args:
        skip: Pagination offset
        limit: Number of results to return
        document_type: Optional filter by document type
        session: Database session with tenant context
        tenant_id: Authenticated tenant ID

    Returns:
        List of policy documents with total count
    """
    try:
        service = PolicyDocumentService(session, tenant_id)
        response = await service.list_policy_documents(
            skip=skip,
            limit=limit,
            document_type=document_type,
        )
        return response

    except ValueError as e:
        raise HTTPException(
            status_code=fastapi_status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        ) from e

    except Exception as e:
        raise HTTPException(
            status_code=fastapi_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list documents: {str(e)}",
        ) from e


@router.delete("/{document_id}", status_code=fastapi_status.HTTP_204_NO_CONTENT)
async def delete_policy_document(
    document_id: UUID,
    session: AsyncSession = Depends(get_tenant_session),
    tenant_id: str = Depends(require_tenant_auth),
) -> None:
    """
    Soft delete policy document and its chunks.

    Args:
        document_id: Document UUID
        session: Database session with tenant context
        tenant_id: Authenticated tenant ID

    Raises:
        HTTPException: If document not found
    """
    service = PolicyDocumentService(session, tenant_id)
    deleted = await service.delete_policy_document(document_id)

    if not deleted:
        raise HTTPException(
            status_code=fastapi_status.HTTP_404_NOT_FOUND,
            detail=f"Policy document {document_id} not found",
        )
