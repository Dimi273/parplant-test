# pylint: disable=too-many-positional-arguments
"""Policy document service for handling PDF upload and vector search."""

import logging
import os
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

from crm_service.config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    MAX_PDF_FILE_SIZE,
    PDF_UPLOAD_DIR,
    POLICY_DOCUMENT_TYPES,
    POLICY_EMBEDDING_MODEL_NAME,
)
from crm_service.schemas import (
    PolicyDocumentListResponse,
    PolicyDocumentResponse,
    PolicyDocumentSearchRequest,
    PolicyDocumentSearchResponse,
    PolicyDocumentSearchResult,
    PolicyDocumentUploadResponse,
)
from crm_service.services.base_service import BaseService
from crm_service.utils.embedding_service import EmbeddingService
from crm_service.utils.pdf_processor import PdfProcessor
from crm_service.utils.text_chunker import TextChunker
from fastapi import UploadFile
from parlant_platform_common.database.models.policy_document import (
    PolicyDocument,
    PolicyDocumentChunk,
)
from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class PolicyDocumentService(BaseService):
    """
    Service for managing policy documents with OCR, chunking, and vector search.

    Handles:
        - PDF upload and validation
        - OCR text extraction (PaddleOCR)
        - Text chunking with overlap
        - Embedding generation (vietnamese-document-embedding)
        - Vector similarity search (pgvector)
    """

    def __init__(self, session: AsyncSession, tenant_id: str) -> None:
        """
        Initialize policy document service.

        Args:
            session: Database session
            tenant_id: Current tenant ID
        """
        super().__init__(session, tenant_id)

        # Initialize utils
        self.pdf_processor = PdfProcessor()
        self.text_chunker = TextChunker(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
        )
        self.embedding_service = EmbeddingService(
            model_name=POLICY_EMBEDDING_MODEL_NAME
        )

        # Ensure upload directory exists
        self.upload_dir = Path(PDF_UPLOAD_DIR) / tenant_id
        self.upload_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            f"PolicyDocumentService initialized for tenant {tenant_id}"
        )

    async def upload_policy_document(
        self,
        file: UploadFile,
        document_type: str,
    ) -> PolicyDocumentUploadResponse:
        """
        Upload and process policy document PDF.

        Flow:
            1. Validate file (size, type, document_type)
            2. Save PDF file to disk
            3. Extract text using OCR (PaddleOCR)
            4. Chunk text with overlap
            5. Generate embeddings for chunks
            6. Save document and chunks to database
            7. Return upload response

        Args:
            file: Uploaded PDF file
            document_type: Type of policy (PURCHASE_POLICY, RETURN_POLICY, EXCHANGE_POLICY)

        Returns:
            Upload response with document metadata

        Raises:
            ValueError: If validation fails
            Exception: If processing fails
        """
        # Validate document type
        if document_type not in POLICY_DOCUMENT_TYPES:
            raise ValueError(
                f"Invalid document_type. Must be one of: {POLICY_DOCUMENT_TYPES}"
            )

        # Validate file
        if not file.filename:
            raise ValueError("Filename is required")

        if not file.filename.lower().endswith(".pdf"):
            raise ValueError("Only PDF files are allowed")

        # Read file content
        file_content = await file.read()
        file_size = len(file_content)

        # Validate file size
        if file_size > MAX_PDF_FILE_SIZE:
            raise ValueError(
                f"File too large: {file_size / (1024*1024):.2f}MB "
                f"(max: {MAX_PDF_FILE_SIZE / (1024*1024):.0f}MB)"
            )

        if file_size == 0:
            raise ValueError("File is empty")

        try:
            # Generate unique filename
            file_id = str(uuid4())
            safe_filename = f"{file_id}_{file.filename}"
            file_path = self.upload_dir / safe_filename

            # Save PDF to disk
            with open(file_path, "wb") as f:
                f.write(file_content)

            logger.info(f"Saved PDF to {file_path}")

            # Extract text from PDF using OCR
            logger.info("Extracting text from PDF...")
            pages = self.pdf_processor.extract_text_from_pdf(str(file_path))

            # Chunk text
            logger.info(f"Chunking text from {len(pages)} pages...")
            chunks = self.text_chunker.chunk_pages(pages)

            if not chunks:
                raise ValueError("No text could be extracted from PDF")

            # Generate embeddings for chunks
            logger.info(f"Generating embeddings for {len(chunks)} chunks...")
            chunk_texts = [chunk["chunk_text"] for chunk in chunks]
            embeddings = self.embedding_service.generate_embeddings_batch(
                chunk_texts
            )

            # Create PolicyDocument record
            policy_document = PolicyDocument(
                id=str(uuid4()),
                tenant_id=self.tenant_id,
                filename=file.filename,
                file_path=str(file_path),
                file_size=file_size,
                document_type=document_type,
                total_chunks=len(chunks),
                uploaded_at=datetime.utcnow(),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )

            # Save document
            await self.save_and_refresh(policy_document)

            logger.info(f"Created PolicyDocument: {policy_document.id}")

            # Create PolicyDocumentChunk records
            chunk_records = []
            for chunk, embedding in zip(chunks, embeddings):
                chunk_record = PolicyDocumentChunk(
                    id=str(uuid4()),
                    tenant_id=self.tenant_id,
                    policy_document_id=policy_document.id,
                    chunk_index=chunk["chunk_index"],
                    chunk_text=chunk["chunk_text"],
                    embedding=embedding,
                    metadata_=chunk.get("metadata", {}),
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow(),
                )
                chunk_records.append(chunk_record)

            # Bulk insert chunks
            self.session.add_all(chunk_records)
            await self.commit()

            logger.info(
                f"Created {len(chunk_records)} chunks for document {policy_document.id}"
            )

            self.log_action("UPLOAD_POLICY_DOCUMENT", UUID(policy_document.id))

            # Return response
            return PolicyDocumentUploadResponse(
                document_id=UUID(policy_document.id),
                filename=policy_document.filename,
                document_type=policy_document.document_type,
                total_chunks=policy_document.total_chunks,
                file_size=policy_document.file_size,
                uploaded_at=policy_document.uploaded_at,
            )

        except Exception as e:
            logger.error(f"Failed to upload policy document: {e}")
            # Clean up file if it was saved
            if "file_path" in locals() and Path(file_path).exists():
                os.remove(file_path)
            raise

    async def search_policy_documents(
        self,
        request: PolicyDocumentSearchRequest,
    ) -> PolicyDocumentSearchResponse:
        """
        Search policy documents using vector similarity.

        Flow:
            1. Generate embedding for query
            2. Perform vector search using pgvector (<=> operator)
            3. Filter by tenant_id and document_type (if provided)
            4. Return top K results with similarity scores

        Args:
            request: Search request with query, k, and optional document_type

        Returns:
            Search response with top K matching chunks

        Raises:
            ValueError: If query is empty
            Exception: If search fails
        """
        try:
            # Generate embedding for query
            logger.info(f"Searching for: {request.query}")
            query_embedding = self.embedding_service.generate_embedding(
                request.query
            )

            # Build search query
            filters = [
                PolicyDocumentChunk.tenant_id == self.tenant_id,
                PolicyDocumentChunk.deleted_at.is_(None),
            ]

            # Filter by document type if provided
            if request.document_type:
                # Join with PolicyDocument to filter by type
                subquery = (
                    select(PolicyDocument.id)
                    .where(
                        and_(
                            PolicyDocument.tenant_id == self.tenant_id,
                            PolicyDocument.document_type == request.document_type,
                            PolicyDocument.deleted_at.is_(None),
                        )
                    )
                )
                filters.append(
                    PolicyDocumentChunk.policy_document_id.in_(subquery)
                )

            # Vector similarity search using pgvector
            # <=> operator returns distance (lower is better)
            # We'll use 1 - distance to get similarity score
            query = (
                select(
                    PolicyDocumentChunk,
                    PolicyDocument.filename,
                    PolicyDocument.document_type,
                    PolicyDocumentChunk.embedding.cosine_distance(
                        query_embedding
                    ).label("distance"),
                )
                .join(
                    PolicyDocument,
                    PolicyDocumentChunk.policy_document_id == PolicyDocument.id,
                )
                .where(and_(*filters))
                .order_by("distance")
                .limit(request.k)
            )

            result = await self.session.execute(query)
            rows = result.all()

            # Format results
            search_results = []
            for row in rows:
                chunk, filename, doc_type, distance = row
                similarity_score = 1 - float(distance)  # Convert distance to similarity

                search_results.append(
                    PolicyDocumentSearchResult(
                        document_id=UUID(chunk.policy_document_id),
                        filename=filename,
                        document_type=doc_type,
                        chunk_text=chunk.chunk_text,
                        chunk_index=chunk.chunk_index,
                        similarity_score=similarity_score,
                        metadata=chunk.metadata_,
                    )
                )

            logger.info(
                f"Found {len(search_results)} results for query: {request.query}"
            )

            return PolicyDocumentSearchResponse(
                results=search_results,
                query=request.query,
                total_results=len(search_results),
            )

        except Exception as e:
            logger.error(f"Search failed: {e}")
            raise

    async def get_policy_document(
        self, document_id: UUID
    ) -> PolicyDocumentResponse | None:
        """
        Get policy document by ID.

        Args:
            document_id: Document UUID

        Returns:
            Document response or None if not found
        """
        document = await self.get_by_id(PolicyDocument, document_id)

        if not document:
            return None

        return PolicyDocumentResponse.model_validate(document)

    async def list_policy_documents(
        self,
        skip: int = 0,
        limit: int = 100,
        document_type: str | None = None,
    ) -> PolicyDocumentListResponse:
        """
        List all policy documents for current tenant.

        Args:
            skip: Offset for pagination
            limit: Number of results to return
            document_type: Optional filter by document type

        Returns:
            List of policy documents with total count
        """
        filters = []

        if document_type:
            if document_type not in POLICY_DOCUMENT_TYPES:
                raise ValueError(f"Invalid document_type: {document_type}")
            filters.append(PolicyDocument.document_type == document_type)

        # Use base service list_with_filters
        documents, total = await self.list_with_filters(
            PolicyDocument,
            filters,
            page=(skip // limit) + 1,
            page_size=limit,
            order_by=desc(PolicyDocument.uploaded_at),
        )

        document_responses = [
            PolicyDocumentResponse.model_validate(doc) for doc in documents
        ]

        return PolicyDocumentListResponse(
            documents=document_responses,
            total=total,
        )

    async def delete_policy_document(self, document_id: UUID) -> bool:
        """
        Soft delete policy document and its chunks.

        Args:
            document_id: Document UUID

        Returns:
            True if deleted, False if not found
        """
        # Soft delete document
        deleted = await self.soft_delete(PolicyDocument, document_id)

        if not deleted:
            return False

        # Soft delete all chunks
        chunks_query = select(PolicyDocumentChunk).where(
            and_(
                PolicyDocumentChunk.policy_document_id == str(document_id),
                PolicyDocumentChunk.tenant_id == self.tenant_id,
                PolicyDocumentChunk.deleted_at.is_(None),
            )
        )

        chunks = await self.execute_query_all(chunks_query)

        for chunk in chunks:
            chunk.deleted_at = func.now()
            await self.save_and_refresh(chunk)

        await self.commit()

        logger.info(
            f"Deleted document {document_id} and {len(chunks)} chunks"
        )

        self.log_action("DELETE_POLICY_DOCUMENT", document_id)

        return True
