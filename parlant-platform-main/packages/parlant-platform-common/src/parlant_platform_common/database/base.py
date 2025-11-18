# pylint: disable=too-many-ancestors
import re
from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import DateTime, Index, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy models.
    Uses declarative_base with type annotations support.
    """


class TimestampMixin:
    """
    Mixin that adds created_at and updated_at timestamp columns.
    Automatically manages these timestamps on insert and update.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
        index=True,
        comment="Record creation timestamp",
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
        comment="Record last update timestamp",
    )


class SoftDeleteMixin:
    """
    Mixin that adds soft delete functionality.
    Records are marked as deleted instead of being physically removed.
    """

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        index=True,
        comment="Record deletion timestamp (NULL if not deleted)",
    )

    @property
    def is_deleted(self) -> bool:
        """Check if record is soft deleted."""
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        """Mark record as deleted."""
        self.deleted_at = datetime.utcnow()

    def restore(self) -> None:
        """Restore soft deleted record."""
        self.deleted_at = None


class TenantMixin:
    """
    Mixin that adds tenant_id for multi-tenancy support.
    All tenant-scoped models should include this mixin.
    """

    tenant_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
        index=True,
        comment="Tenant identifier for data isolation",
    )

    @declared_attr
    def __table_args__(self) -> tuple:
        """Add composite index with tenant_id for better query performance."""
        # This will be extended by child classes
        return (Index(f"ix_{self.__tablename__}_tenant_id", "tenant_id"),)


class UUIDMixin:
    """
    Mixin that adds UUID primary key.
    Uses UUID v4 for globally unique identifiers.
    """

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
        comment="UUID primary key",
    )


class AuditMixin:
    """
    Mixin that adds audit trail columns.
    Tracks who created and last modified the record.
    """

    created_by: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
        comment="User ID who created this record",
    )

    updated_by: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
        comment="User ID who last updated this record",
    )


class VersionMixin:
    """
    Mixin that adds optimistic locking version column.
    Prevents concurrent update conflicts.
    """

    version: Mapped[int] = mapped_column(
        default=1,
        nullable=False,
        comment="Version number for optimistic locking",
    )


class BaseModel(Base, UUIDMixin, TimestampMixin):
    """
    Base model with UUID primary key and timestamps.
    Use for platform-level models (non-tenant-specific).

    Includes:
    - id (UUID primary key)
    - created_at, updated_at (timestamps)
    """

    __abstract__ = True


class TenantBaseModel(Base, UUIDMixin, TimestampMixin, TenantMixin):
    """
    Base model for tenant-scoped data.
    Use for all models that belong to a specific tenant.

    Includes:
    - id (UUID primary key)
    - tenant_id (tenant isolation)
    - created_at, updated_at (timestamps)
    """

    __abstract__ = True

    @declared_attr
    def __table_args__(self) -> tuple:
        """Add composite indexes for tenant queries."""
        return (
            Index(f"ix_{self.__tablename__}_tenant_created", "tenant_id", "created_at"),
        )


class SoftDeleteBaseModel(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """
    Base model with soft delete support.
    Use for models where data should be archived instead of deleted.

    Includes:
    - id (UUID primary key)
    - created_at, updated_at (timestamps)
    - deleted_at (soft delete)
    """

    __abstract__ = True


class TenantSoftDeleteBaseModel(
    Base, UUIDMixin, TimestampMixin, TenantMixin, SoftDeleteMixin
):
    """
    Base model for tenant-scoped data with soft delete.
    Most common base for business models.

    Includes:
    - id (UUID primary key)
    - tenant_id (tenant isolation)
    - created_at, updated_at (timestamps)
    - deleted_at (soft delete)
    """

    __abstract__ = True

    @declared_attr
    def __table_args__(self) -> tuple:
        """Add composite indexes for tenant queries and soft delete filtering."""
        return (
            Index(
                f"ix_{self.__tablename__}_tenant_active",
                "tenant_id",
                "deleted_at",
            ),
            Index(
                f"ix_{self.__tablename__}_tenant_created",
                "tenant_id",
                "created_at",
            ),
        )


class AuditedBaseModel(
    Base, UUIDMixin, TimestampMixin, TenantMixin, SoftDeleteMixin, AuditMixin
):
    """
    Fully audited base model with all tracking features.
    Use for sensitive business data requiring full audit trail.

    Includes:
    - id (UUID primary key)
    - tenant_id (tenant isolation)
    - created_at, updated_at (timestamps)
    - deleted_at (soft delete)
    - created_by, updated_by (audit trail)
    """

    __abstract__ = True

    @declared_attr
    def __table_args__(self) -> tuple:
        """Add comprehensive indexes for auditing queries."""
        return (
            Index(
                f"ix_{self.__tablename__}_tenant_active",
                "tenant_id",
                "deleted_at",
            ),
            Index(
                f"ix_{self.__tablename__}_created_by",
                "created_by",
                "created_at",
            ),
        )


def get_table_name(class_name: str) -> str:
    """
    Convert class name to snake_case table name.

    Examples:
        CustomerOrder -> customer_order
        ProductCategory -> product_category

    Args:
        class_name: CamelCase class name

    Returns:
        snake_case table name
    """
    # Insert underscore before uppercase letters
    name = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", class_name)
    # Handle sequences of uppercase letters
    name = re.sub("([a-z0-9])([A-Z])", r"\1_\2", name)
    return name.lower()


def create_indexes_for_foreign_keys(
    model_class: type[Base], *foreign_keys: str
) -> tuple:
    """
    Helper to create indexes for foreign key columns.

    Args:
        model_class: SQLAlchemy model class
        *foreign_keys: Column names to index

    Returns:
        Tuple of Index objects
    """
    indexes = []
    for fk in foreign_keys:
        index_name = f"ix_{model_class.__tablename__}_{fk}"
        indexes.append(Index(index_name, fk))
    return tuple(indexes)


class QueryFilterMixin:
    """
    Mixin with common query filtering methods.
    Can be used with models that have tenant_id and deleted_at.
    """

    @classmethod
    def active_only(cls, query: Any) -> Any:
        """Filter query to return only non-deleted records."""
        if hasattr(cls, "deleted_at"):
            return query.filter(cls.deleted_at.is_(None))
        return query

    @classmethod
    def for_tenant(cls, query: Any, tenant_id: str) -> Any:
        """Filter query to return only records for specific tenant."""
        if hasattr(cls, "tenant_id"):
            return query.filter(cls.tenant_id == tenant_id)
        return query

    @classmethod
    def active_for_tenant(cls, query: Any, tenant_id: str) -> Any:
        """Filter query for active records of specific tenant."""
        query = cls.for_tenant(query, tenant_id)
        query = cls.active_only(query)
        return query
