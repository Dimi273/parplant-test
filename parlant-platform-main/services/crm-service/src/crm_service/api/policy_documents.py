# pylint: disable=too-many-positional-arguments
"""Policy document API endpoints for PDF upload and vector search."""

from uuid import UUID

from crm_service.schemas import (
    PolicyDocumentListResponse,
    PolicyDocumentResponse,
    PolicyDocumentSearchRequest,
    PolicyDocumentSearchResponse,
    PolicyDocumentUploadResponse,
)
from crm_service.services.policy_document_service import (
    PolicyDocumentService,
)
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
from parlant_platform_common.database import get_tenant_session_dep
from parlant_platform_common.multi_tenancy import require_tenant_id
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/policy-documents", tags=["policy-documents"])


@router.post(
    "/upload",
    response_model=PolicyDocumentUploadResponse,
    status_code=fastapi_status.HTTP_201_CREATED,
)
async def upload_policy_document(
    file: UploadFile = File(..., description="PDF file to upload"),
    document_type: str = Form(
        ...,
        description="Policy type (PURCHASE_POLICY, RETURN_POLICY, EXCHANGE_POLICY)",
    ),
    tenant_id: str = Depends(require_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PolicyDocumentUploadResponse:
    """
    Upload policy document PDF for OCR and vector indexing.

    Process:
        1. Validate PDF file (size, format)
        2. Extract text using OCR (PaddleOCR)
        3. Chunk text with overlap
        4. Generate embeddings (vietnamese-document-embedding)
        5. Store in database with vector index

    Args:
        file: PDF file (max 50MB)
        document_type: Type of policy document
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

    Returns:
        Upload response with document metadata

    Raises:
        HTTPException: If upload or processing fails
    """
    try:
        service = PolicyDocumentService(session, tenant_id)
        response = await service.upload_policy_document(
            file=file,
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
            detail=f"Failed to upload document: {str(e)}",
        ) from e


@router.post("/search", response_model=PolicyDocumentSearchResponse)
async def search_policy_documents(
    request: PolicyDocumentSearchRequest,
    tenant_id: str = Depends(require_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PolicyDocumentSearchResponse:
    """
    Search policy documents using semantic similarity.

    Uses vector search (pgvector) to find chunks most similar to query.

    Args:
        request: Search request with query, k, and optional document_type filter
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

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
    tenant_id: str = Depends(require_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PolicyDocumentResponse:
    """
    Get policy document by ID.

    Args:
        document_id: Document UUID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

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
    tenant_id: str = Depends(require_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> PolicyDocumentListResponse:
    """
    List all policy documents for current tenant.

    Args:
        skip: Pagination offset
        limit: Number of results to return
        document_type: Optional filter by document type
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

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
    tenant_id: str = Depends(require_tenant_id),
    session: AsyncSession = Depends(get_tenant_session_dep),
) -> None:
    """
    Soft delete policy document and its chunks.

    Args:
        document_id: Document UUID
        tenant_id: Current tenant ID (from JWT)
        session: Database session with tenant context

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
