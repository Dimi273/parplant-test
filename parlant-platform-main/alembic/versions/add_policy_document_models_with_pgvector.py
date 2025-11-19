"""add policy document models with pgvector support

Revision ID: 4f8e9a2b5c1d
Revises: 3dcb69de410f
Create Date: 2025-01-19 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision: str = '4f8e9a2b5c1d'
down_revision: Union[str, None] = '3dcb69de410f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade database schema."""
    # Enable pgvector extension
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')

    # Create policy_documents table
    op.create_table(
        'policy_documents',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('tenant_id', sa.String(length=36), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),

        # File information
        sa.Column('filename', sa.String(length=255), nullable=False,
                  comment='Original filename of the uploaded PDF'),
        sa.Column('file_path', sa.String(length=512), nullable=False,
                  comment='Storage path of the PDF file'),
        sa.Column('file_size', sa.Integer(), nullable=False,
                  comment='File size in bytes'),

        # Document type and metadata
        sa.Column('document_type', sa.String(length=50), nullable=False,
                  comment='Policy type (PURCHASE_POLICY, RETURN_POLICY, EXCHANGE_POLICY)'),
        sa.Column('total_chunks', sa.Integer(), nullable=False,
                  server_default='0',
                  comment='Total number of text chunks extracted from document'),

        # Upload tracking
        sa.Column('uploaded_at', sa.DateTime(), nullable=False,
                  comment='Timestamp when document was uploaded'),

        # Processing status tracking
        sa.Column('processing_status', sa.String(length=50), nullable=False,
                  server_default='PENDING',
                  comment='Processing status: PENDING, PROCESSING, COMPLETED, FAILED'),
        sa.Column('processing_error', sa.Text(), nullable=True,
                  comment='Error message if processing failed'),
        sa.Column('processing_started_at', sa.DateTime(), nullable=True,
                  comment='Timestamp when processing started'),
        sa.Column('processing_completed_at', sa.DateTime(), nullable=True,
                  comment='Timestamp when processing completed'),

        sa.PrimaryKeyConstraint('id'),
    )

    # Create indexes for policy_documents
    op.create_index('ix_policy_documents_filename', 'policy_documents', ['filename'])
    op.create_index('ix_policy_documents_document_type', 'policy_documents', ['document_type'])
    op.create_index('ix_policy_documents_processing_status', 'policy_documents', ['processing_status'])
    op.create_index('ix_policy_documents_tenant_type', 'policy_documents', ['tenant_id', 'document_type'])
    op.create_index('ix_policy_documents_tenant_uploaded', 'policy_documents', ['tenant_id', 'uploaded_at'])
    op.create_index('ix_policy_documents_tenant_active', 'policy_documents', ['tenant_id', 'deleted_at'])
    op.create_index('ix_policy_documents_status', 'policy_documents', ['tenant_id', 'processing_status'])

    # Create policy_document_chunks table
    op.create_table(
        'policy_document_chunks',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('tenant_id', sa.String(length=36), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('deleted_at', sa.DateTime(), nullable=True),

        # Foreign key to parent document
        sa.Column('policy_document_id', postgresql.UUID(as_uuid=False), nullable=False,
                  comment='Reference to parent policy document'),

        # Chunk content
        sa.Column('chunk_index', sa.Integer(), nullable=False,
                  comment='Sequential index of this chunk in the document'),
        sa.Column('chunk_text', sa.Text(), nullable=False,
                  comment='Text content of this chunk'),

        # Vector embedding (768 dimensions for vietnamese-document-embedding)
        sa.Column('embedding', Vector(768), nullable=False,
                  comment='Vector embedding for semantic search'),

        # Metadata
        sa.Column('metadata', postgresql.JSON(), nullable=True,
                  comment='Additional metadata (page_number, position, etc.)'),

        sa.PrimaryKeyConstraint('id'),
    )

    # Create indexes for policy_document_chunks
    op.create_index('ix_policy_chunks_policy_document_id', 'policy_document_chunks', ['policy_document_id'])
    op.create_index('ix_policy_chunks_tenant_document', 'policy_document_chunks', ['tenant_id', 'policy_document_id'])
    op.create_index('ix_policy_chunks_document_index', 'policy_document_chunks', ['policy_document_id', 'chunk_index'])
    op.create_index('ix_policy_chunks_tenant_active', 'policy_document_chunks', ['tenant_id', 'deleted_at'])

    # Create HNSW index for vector similarity search
    op.execute("""
        CREATE INDEX ix_policy_chunks_embedding_hnsw
        ON policy_document_chunks
        USING hnsw (embedding vector_cosine_ops)
        WITH (m = 16, ef_construction = 64)
    """)


def downgrade() -> None:
    """Downgrade database schema."""
    # Drop indexes first
    op.drop_index('ix_policy_chunks_embedding_hnsw', table_name='policy_document_chunks')
    op.drop_index('ix_policy_chunks_tenant_active', table_name='policy_document_chunks')
    op.drop_index('ix_policy_chunks_document_index', table_name='policy_document_chunks')
    op.drop_index('ix_policy_chunks_tenant_document', table_name='policy_document_chunks')
    op.drop_index('ix_policy_chunks_policy_document_id', table_name='policy_document_chunks')

    op.drop_index('ix_policy_documents_status', table_name='policy_documents')
    op.drop_index('ix_policy_documents_tenant_active', table_name='policy_documents')
    op.drop_index('ix_policy_documents_tenant_uploaded', table_name='policy_documents')
    op.drop_index('ix_policy_documents_tenant_type', table_name='policy_documents')
    op.drop_index('ix_policy_documents_processing_status', table_name='policy_documents')
    op.drop_index('ix_policy_documents_document_type', table_name='policy_documents')
    op.drop_index('ix_policy_documents_filename', table_name='policy_documents')

    # Drop tables
    op.drop_table('policy_document_chunks')
    op.drop_table('policy_documents')

    # Note: We don't drop the vector extension as other tables might use it
