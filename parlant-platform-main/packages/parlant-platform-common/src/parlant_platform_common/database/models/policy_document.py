# pylint: disable=too-many-ancestors, duplicate-code
"""Policy document models for PDF upload and vector search."""

from datetime import datetime

from parlant_platform_common.database.base import TenantSoftDeleteBaseModel
from pgvector.sqlalchemy import Vector
from sqlalchemy import Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column


class PolicyDocument(TenantSoftDeleteBaseModel):
    """
    Policy document model for uploaded PDFs.
    Stores metadata about uploaded policy documents (purchase, return, exchange policies).
    """

    __tablename__ = "policy_documents"

    # File information
    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
        comment="Original filename of the uploaded PDF",
    )
    file_path: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
        comment="Storage path of the PDF file",
    )
    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="File size in bytes",
    )

    # Document type and metadata
    document_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Policy type (PURCHASE_POLICY, RETURN_POLICY, EXCHANGE_POLICY)",
    )
    total_chunks: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total number of text chunks extracted from document",
    )

    # Upload tracking
    uploaded_at: Mapped[datetime] = mapped_column(
        nullable=False,
        default=datetime.utcnow,
        comment="Timestamp when document was uploaded",
    )

    # Processing status tracking
    processing_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="PENDING",
        index=True,
        comment="Processing status: PENDING, PROCESSING, COMPLETED, FAILED",
    )
    processing_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        default=None,
        comment="Error message if processing failed",
    )
    processing_started_at: Mapped[datetime | None] = mapped_column(
        nullable=True,
        default=None,
        comment="Timestamp when processing started",
    )
    processing_completed_at: Mapped[datetime | None] = mapped_column(
        nullable=True,
        default=None,
        comment="Timestamp when processing completed",
    )

    __table_args__ = (
        Index("ix_policy_documents_tenant_type", "tenant_id", "document_type"),
        Index("ix_policy_documents_tenant_uploaded", "tenant_id", "uploaded_at"),
        Index("ix_policy_documents_tenant_active", "tenant_id", "deleted_at"),
        Index("ix_policy_documents_status", "tenant_id", "processing_status"),
    )


class PolicyDocumentChunk(TenantSoftDeleteBaseModel):
    """
    Policy document chunk model for vector search.
    Stores text chunks with embeddings for semantic similarity search.
    """

    __tablename__ = "policy_document_chunks"

    # Foreign key to parent document
    policy_document_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        nullable=False,
        index=True,
        comment="Reference to parent policy document",
    )

    # Chunk content
    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Sequential index of this chunk in the document",
    )
    chunk_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Text content of this chunk",
    )

    # Vector embedding (768 dimensions for vietnamese-document-embedding)
    embedding: Mapped[Vector] = mapped_column(
        Vector(768),
        nullable=False,
        comment="Vector embedding for semantic search",
    )

    # Metadata
    metadata_: Mapped[dict] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        default=None,
        comment="Additional metadata (page_number, position, etc.)",
    )

    __table_args__ = (
        Index(
            "ix_policy_chunks_tenant_document",
            "tenant_id",
            "policy_document_id",
        ),
        Index(
            "ix_policy_chunks_document_index",
            "policy_document_id",
            "chunk_index",
        ),
        # HNSW index for vector similarity search
        Index(
            "ix_policy_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        Index(
            "ix_policy_chunks_tenant_active",
            "tenant_id",
            "deleted_at",
        ),
    )
