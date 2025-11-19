# pylint: disable=too-many-positional-arguments
"""Policy document service for handling PDF upload and vector search."""

import asyncio
import logging
import time
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

from crm_service.config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DB_BATCH_INSERT_SIZE,
    LARGE_PDF_PAGE_THRESHOLD,
    MAX_PDF_FILE_SIZE,
    PDF_UPLOAD_DIR,
    POLICY_DOCUMENT_TYPES,
    POLICY_EMBEDDING_MODEL_NAME,
    PROCESSING_STATUS_COMPLETED,
    PROCESSING_STATUS_FAILED,
    PROCESSING_STATUS_PENDING,
    PROCESSING_STATUS_PROCESSING,
)
from crm_service.schemas import (
    PolicyDocumentListResponse,
    PolicyDocumentResponse,
    PolicyDocumentSearchRequest,
    PolicyDocumentSearchResponse,
    PolicyDocumentSearchResult,
    PolicyDocumentStatusResponse,
    PolicyDocumentUploadResponse,
)
from crm_service.services.base_service import BaseService
from crm_service.utils.embedding_service import get_embedding_service
from crm_service.utils.pdf_processor import PdfProcessor
from crm_service.utils.state_machine import ProcessingStateMachine, ProcessingStatus
from crm_service.utils.storage_service import AsyncLocalStorage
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
        - Background processing for OCR and embedding
        - Text chunking with overlap
        - Embedding generation (vietnamese-document-embedding)
        - Vector similarity search (pgvector)
        - Status tracking for async processing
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
        self.embedding_service = get_embedding_service()

        # Initialize storage
        storage_base_dir = Path(PDF_UPLOAD_DIR)
        self.storage = AsyncLocalStorage(str(storage_base_dir))

        logger.info(
            f"PolicyDocumentService initialized for tenant {tenant_id}"
        )

    def _update_status(
        self,
        document: PolicyDocument,
        new_status: str
    ) -> None:
        """
        Update document status with validation.

        Args:
            document: Document to update
            new_status: Target status

        Raises:
            ValueError: If transition is invalid
        """
        ProcessingStateMachine.validate_transition(
            document.processing_status,
            new_status
        )
        logger.info(
            f"Document {document.id} status transition: "
            f"{document.processing_status} → {new_status}"
        )
        document.processing_status = new_status

    async def upload_policy_document(
        self,
        file: UploadFile,
        document_type: str,
    ) -> PolicyDocumentUploadResponse:
        """
        Upload policy document PDF (fast response with background processing).

        Flow:
            1. Validate file (size, type, document_type)
            2. Save PDF file to storage (async)
            3. Create document record with PENDING status
            4. Return immediately (background task will process)

        Args:
            file: Uploaded PDF file
            document_type: Type of policy (PURCHASE_POLICY, RETURN_POLICY, EXCHANGE_POLICY)

        Returns:
            Upload response with PENDING status

        Raises:
            ValueError: If validation fails
            Exception: If upload fails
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
            # Create tenant-specific subdirectory
            tenant_storage = AsyncLocalStorage(
                str(Path(self.storage.base_dir) / self.tenant_id)
            )

            # Save PDF to storage (async) - correct parameter order
            metadata = await tenant_storage.write_file(file_content, file.filename)

            # Extract relative path from base storage dir
            relative_path = str(
                Path(metadata.storage_path).relative_to(self.storage.base_dir)
            )

            logger.info(f"Saved PDF: {relative_path} ({metadata.size_bytes} bytes)")

            # Create PolicyDocument record with PENDING status
            policy_document = PolicyDocument(
                id=str(uuid4()),
                tenant_id=self.tenant_id,
                filename=file.filename,
                file_path=relative_path,
                file_size=file_size,
                document_type=document_type,
                total_chunks=0,
                processing_status=PROCESSING_STATUS_PENDING,
                uploaded_at=datetime.utcnow(),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )

            # Save document
            await self.save_and_refresh(policy_document)
            await self.commit()

            logger.info(
                f"Created PolicyDocument: {policy_document.id} "
                f"with status {PROCESSING_STATUS_PENDING}"
            )

            self.log_action("UPLOAD_POLICY_DOCUMENT", UUID(policy_document.id))

            # Return immediately (processing will be done by background task)
            return PolicyDocumentUploadResponse(
                document_id=UUID(policy_document.id),
                filename=policy_document.filename,
                document_type=policy_document.document_type,
                file_size=policy_document.file_size,
                processing_status=PROCESSING_STATUS_PENDING,
                message="Document uploaded. Processing will start shortly.",
                uploaded_at=policy_document.uploaded_at,
            )

        except Exception as e:
            logger.error(f"Failed to upload policy document: {e}")
            # Clean up file if it was saved
            if "relative_path" in locals():
                try:
                    await self.storage.delete_file(relative_path)
                except Exception:
                    pass
            raise

    async def process_document_background(
        self,
        document_id: UUID,
    ) -> None:
        """
        Background task to process uploaded document (OCR + embedding).

        Flow:
            1. Update status to PROCESSING
            2. Extract text using OCR (run in thread pool)
            3. Chunk text with overlap
            4. Generate embeddings (streaming, run in thread pool)
            5. Save chunks to database (batch insert)
            6. Update status to COMPLETED

        Args:
            document_id: Document UUID

        Note:
            This should be called as a FastAPI background task
        """
        start_time = time.time()

        try:
            # Get document
            document = await self.get_by_id(PolicyDocument, document_id)
            if not document:
                logger.error(f"Document {document_id} not found")
                return

            # Update status to PROCESSING (with validation)
            self._update_status(document, PROCESSING_STATUS_PROCESSING)
            document.processing_started_at = datetime.utcnow()
            await self.save_and_refresh(document)
            await self.commit()

            logger.info(f"Processing document {document_id}...")

            # Get full file path from storage
            full_path = Path(self.storage.base_dir) / document.file_path

            # Extract text from PDF using OCR (CPU-bound, run in executor)
            logger.info("Extracting text from PDF...")
            loop = asyncio.get_event_loop()
            pages = await loop.run_in_executor(
                None,
                self.pdf_processor.extract_text_from_pdf,
                str(full_path),
            )

            # Adaptive processing strategy based on document size
            logger.info(f"Processing text from {len(pages)} pages...")
            is_large_document = len(pages) > LARGE_PDF_PAGE_THRESHOLD

            if is_large_document:
                logger.info(
                    f"Large document detected ({len(pages)} pages > "
                    f"{LARGE_PDF_PAGE_THRESHOLD} threshold). "
                    f"Using memory-optimized streaming mode."
                )
                total_chunks = await self._process_large_document(document, pages)
            else:
                logger.info(
                    f"Standard document size ({len(pages)} pages). "
                    f"Using batch processing mode."
                )
                total_chunks = await self._process_standard_document(document, pages)

            # Update document status to COMPLETED (with validation)
            self._update_status(document, PROCESSING_STATUS_COMPLETED)
            document.total_chunks = total_chunks
            document.processing_completed_at = datetime.utcnow()
            document.processing_error = None
            await self.save_and_refresh(document)
            await self.commit()

            processing_time = time.time() - start_time
            logger.info(
                f"Document {document_id} processed successfully in "
                f"{processing_time:.2f}s. Created {total_chunks} chunks "
                f"({'streaming' if is_large_document else 'batch'} mode)."
            )

        except Exception as e:
            # Rollback any partial transactions before attempting error handling
            await self.session.rollback()

            logger.error(
                f"Document processing failed for {document_id}: {e}",
                exc_info=True,  # Include full traceback for debugging
            )

            try:
                # Re-fetch document with clean session after rollback
                document = await self.get_by_id(PolicyDocument, document_id)
                if document:
                    # Validate state transition before updating
                    self._update_status(document, PROCESSING_STATUS_FAILED)
                    # Truncate error message to prevent TEXT column overflow
                    document.processing_error = str(e)[:500]
                    document.processing_completed_at = datetime.utcnow()

                    await self.save_and_refresh(document)
                    await self.commit()

                    logger.info(f"Document {document_id} marked as FAILED")

            except Exception as update_error:
                # If error status update fails, log but don't raise
                # Document will stay in PROCESSING state for manual investigation
                await self.session.rollback()
                logger.error(
                    f"Failed to update error status for {document_id}: {update_error}",
                    exc_info=True,  # Include full traceback
                )

    async def _process_standard_document(
        self,
        document: PolicyDocument,
        pages: list[dict],
    ) -> int:
        """
        Process document using standard in-memory approach (< 100 pages).

        Chunks all pages at once and generates embeddings in batches.
        Suitable for most documents.

        Args:
            document: PolicyDocument being processed
            pages: List of page dictionaries from OCR

        Returns:
            Total number of chunks created

        Raises:
            ValueError: If no text could be extracted
        """
        # Chunk all pages
        chunks = self.text_chunker.chunk_pages(pages)

        if not chunks:
            raise ValueError("No text could be extracted from PDF")

        # Initialize embedding service
        await self.embedding_service.initialize()

        # Generate embeddings using streaming
        logger.info(
            f"Generating embeddings for {len(chunks)} chunks (standard mode)..."
        )
        chunk_records = []
        chunk_index = 0

        async for embedding in self.embedding_service.generate_embeddings_streaming(
            [c["chunk_text"] for c in chunks]
        ):
            chunk = chunks[chunk_index]

            chunk_record = PolicyDocumentChunk(
                id=str(uuid4()),
                tenant_id=self.tenant_id,
                policy_document_id=document.id,
                chunk_index=chunk["chunk_index"],
                chunk_text=chunk["chunk_text"],
                embedding=embedding,
                metadata_=chunk.get("metadata", {}),
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            chunk_records.append(chunk_record)
            chunk_index += 1

            # Batch insert every DB_BATCH_INSERT_SIZE records
            if len(chunk_records) >= DB_BATCH_INSERT_SIZE:
                self.session.add_all(chunk_records)
                await self.commit()
                logger.info(f"Inserted batch of {len(chunk_records)} chunks")
                chunk_records = []

        # Insert remaining chunks
        if chunk_records:
            self.session.add_all(chunk_records)
            await self.commit()
            logger.info(f"Inserted final batch of {len(chunk_records)} chunks")

        return chunk_index

    async def _process_large_document(
        self,
        document: PolicyDocument,
        pages: list[dict],
    ) -> int:
        """
        Process large document using streaming approach (> 100 pages).

        Processes pages one at a time, generating chunks and embeddings
        incrementally to avoid memory exhaustion.

        Args:
            document: PolicyDocument being processed
            pages: List of page dictionaries from OCR

        Returns:
            Total number of chunks created
        """
        # Initialize embedding service
        await self.embedding_service.initialize()

        total_chunks = 0
        chunk_records = []

        logger.info(
            f"Processing {len(pages)} pages in streaming mode "
            f"(memory-optimized for large documents)..."
        )

        # Process pages one at a time
        for page_num, page in enumerate(pages, start=1):
            if not page.get("text", "").strip():
                logger.warning(f"Skipping empty page {page_num}")
                continue

            # Chunk single page
            page_metadata = {
                "page_number": page.get("page_number", page_num),
                "coordinates": page.get("coordinates", []),
            }

            page_chunks = self.text_chunker.chunk_text(page["text"], page_metadata)

            # Generate embeddings for this page's chunks
            for chunk in page_chunks:
                embedding = await self.embedding_service.generate_embedding(
                    chunk["chunk_text"]
                )

                chunk_record = PolicyDocumentChunk(
                    id=str(uuid4()),
                    tenant_id=self.tenant_id,
                    policy_document_id=document.id,
                    chunk_index=total_chunks,
                    chunk_text=chunk["chunk_text"],
                    embedding=embedding,
                    metadata_=chunk.get("metadata", {}),
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow(),
                )
                chunk_records.append(chunk_record)
                total_chunks += 1

                # Batch insert
                if len(chunk_records) >= DB_BATCH_INSERT_SIZE:
                    self.session.add_all(chunk_records)
                    await self.commit()
                    logger.info(
                        f"Inserted batch of {len(chunk_records)} chunks "
                        f"(page {page_num}/{len(pages)})"
                    )
                    chunk_records = []

            # Log progress every 10 pages
            if page_num % 10 == 0:
                logger.info(
                    f"Progress: {page_num}/{len(pages)} pages, "
                    f"{total_chunks} chunks created"
                )

        # Insert remaining chunks
        if chunk_records:
            self.session.add_all(chunk_records)
            await self.commit()
            logger.info(f"Inserted final batch of {len(chunk_records)} chunks")

        return total_chunks

    async def get_document_status(
        self, document_id: UUID
    ) -> PolicyDocumentStatusResponse:
        """
        Get processing status of document.

        Args:
            document_id: Document UUID

        Returns:
            Status response with progress information

        Raises:
            ValueError: If document not found
        """
        document = await self.get_by_id(PolicyDocument, document_id)

        if not document:
            raise ValueError(f"Document {document_id} not found")

        # Calculate progress percentage
        progress_map = {
            PROCESSING_STATUS_PENDING: 0,
            PROCESSING_STATUS_PROCESSING: 50,
            PROCESSING_STATUS_COMPLETED: 100,
            PROCESSING_STATUS_FAILED: 0,
        }
        progress = progress_map.get(document.processing_status, 0)

        # Calculate processing time
        processing_time = None
        if document.processing_started_at and document.processing_completed_at:
            delta = (
                document.processing_completed_at
                - document.processing_started_at
            )
            processing_time = delta.total_seconds()

        return PolicyDocumentStatusResponse(
            document_id=UUID(document.id),
            processing_status=document.processing_status,
            progress_percentage=progress,
            total_chunks=document.total_chunks,
            error_message=document.processing_error,
            processing_time_seconds=processing_time,
        )

    async def search_policy_documents(
        self,
        request: PolicyDocumentSearchRequest,
    ) -> PolicyDocumentSearchResponse:
        """
        Search policy documents using vector similarity.

        Flow:
            1. Generate embedding for query (async)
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
            # Generate embedding for query (async)
            logger.info(f"Searching for: {request.query}")
            query_embedding = await self.embedding_service.generate_embedding(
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
                subquery = select(PolicyDocument.id).where(
                    and_(
                        PolicyDocument.tenant_id == self.tenant_id,
                        PolicyDocument.document_type == request.document_type,
                        PolicyDocument.deleted_at.is_(None),
                        PolicyDocument.processing_status
                        == PROCESSING_STATUS_COMPLETED,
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
                similarity_score = (
                    1 - float(distance)
                )  # Convert distance to similarity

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

        # Soft delete all chunks using base service method
        deleted_count = await self.soft_delete_related(
            PolicyDocumentChunk,
            [
                PolicyDocumentChunk.policy_document_id == str(document_id),
                PolicyDocumentChunk.tenant_id == self.tenant_id,
                PolicyDocumentChunk.deleted_at.is_(None),
            ]
        )

        logger.info(
            f"Deleted document {document_id} and {deleted_count} chunks"
        )

        self.log_action("DELETE_POLICY_DOCUMENT", document_id)

        return True
