"""Storage abstraction layer for file operations."""

import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import AsyncIterator, Optional
from uuid import uuid4

import aiofiles

from crm_service.utils.exceptions import StorageError

logger = logging.getLogger(__name__)


@dataclass
class StorageMetadata:
    """
    Metadata for stored files.

    Attributes:
        content_type: MIME type of the file
        size_bytes: File size in bytes
        storage_path: Full storage path
        checksum: Optional file checksum (MD5, SHA256, etc.)
        created_at: Timestamp when file was stored
    """
    content_type: str
    size_bytes: int
    storage_path: str
    checksum: Optional[str] = None
    created_at: Optional[datetime] = None


class IStorageService(ABC):
    """Abstract storage interface for pluggable storage backends."""

    @abstractmethod
    async def write_file(
        self,
        content: bytes,
        filename: str,
        content_type: str = "application/octet-stream"
    ) -> StorageMetadata:
        """
        Write file to storage.

        Args:
            content: File content bytes
            filename: Original filename
            content_type: MIME type

        Returns:
            Storage metadata with path and size

        Raises:
            StorageError: If write fails
        """
        pass

    @abstractmethod
    async def read_file(self, storage_path: str) -> bytes:
        """
        Read entire file from storage.

        Args:
            storage_path: Path returned from write_file()

        Returns:
            File content bytes

        Raises:
            StorageError: If read fails or file not found
        """
        pass

    @abstractmethod
    async def read_file_stream(
        self,
        storage_path: str,
        chunk_size: int = 8192
    ) -> AsyncIterator[bytes]:
        """
        Read file as async stream (for large files).

        Args:
            storage_path: Path returned from write_file()
            chunk_size: Bytes per chunk

        Yields:
            File content chunks

        Raises:
            StorageError: If read fails
        """
        pass

    @abstractmethod
    async def delete_file(self, storage_path: str) -> bool:
        """
        Delete file from storage.

        Args:
            storage_path: Path returned from write_file()

        Returns:
            True if deleted, False if not found

        Raises:
            StorageError: If delete fails
        """
        pass

    @abstractmethod
    async def file_exists(self, storage_path: str) -> bool:
        """
        Check if file exists.

        Args:
            storage_path: Path to check

        Returns:
            True if file exists
        """
        pass

    @abstractmethod
    async def get_presigned_url(
        self,
        storage_path: str,
        expiration_seconds: int = 3600
    ) -> str:
        """
        Get temporary download URL (for cloud storage).

        Args:
            storage_path: Path returned from write_file()
            expiration_seconds: URL validity period

        Returns:
            Presigned download URL

        Raises:
            StorageError: If URL generation fails
        """
        pass


class AsyncLocalStorage(IStorageService):
    """
    Local filesystem storage with async I/O.

    Attributes:
        base_dir: Base directory path for file storage
    """

    def __init__(self, base_dir: str) -> None:
        """
        Initialize local storage.

        Args:
            base_dir: Base directory for file storage
        """
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"AsyncLocalStorage initialized: {self.base_dir}")

    async def write_file(
        self,
        content: bytes,
        filename: str,
        content_type: str = "application/octet-stream"
    ) -> StorageMetadata:
        """
        Write file to local filesystem asynchronously.

        Args:
            content: File content bytes
            filename: Original filename
            content_type: MIME type

        Returns:
            Storage metadata

        Raises:
            StorageError: If write fails
        """
        try:
            # Generate safe storage path with UUID
            file_id = uuid4()
            safe_filename = f"{file_id}_{filename}"
            storage_path = self.base_dir / safe_filename
            storage_path.parent.mkdir(parents=True, exist_ok=True)

            # Write async
            async with aiofiles.open(storage_path, "wb") as f:
                await f.write(content)

            logger.info(f"File written: {storage_path} ({len(content)} bytes)")

            return StorageMetadata(
                content_type=content_type,
                size_bytes=len(content),
                storage_path=str(storage_path),
                created_at=datetime.utcnow()
            )

        except Exception as e:
            logger.error(f"Failed to write file {filename}: {e}")
            raise StorageError(f"Write failed: {e}") from e

    async def read_file(self, storage_path: str) -> bytes:
        """
        Read file from local filesystem asynchronously.

        Args:
            storage_path: Full file path

        Returns:
            File content bytes

        Raises:
            StorageError: If read fails
        """
        try:
            async with aiofiles.open(storage_path, "rb") as f:
                content = await f.read()

            logger.info(f"File read: {storage_path} ({len(content)} bytes)")
            return content

        except FileNotFoundError as e:
            raise StorageError(f"File not found: {storage_path}") from e
        except Exception as e:
            logger.error(f"Failed to read file {storage_path}: {e}")
            raise StorageError(f"Read failed: {e}") from e

    async def read_file_stream(
        self,
        storage_path: str,
        chunk_size: int = 8192
    ) -> AsyncIterator[bytes]:
        """
        Stream file in chunks.

        Args:
            storage_path: Full file path
            chunk_size: Bytes per chunk

        Yields:
            File content chunks

        Raises:
            StorageError: If stream fails
        """
        try:
            async with aiofiles.open(storage_path, "rb") as f:
                while True:
                    chunk = await f.read(chunk_size)
                    if not chunk:
                        break
                    yield chunk
        except Exception as e:
            logger.error(f"Failed to stream file {storage_path}: {e}")
            raise StorageError(f"Stream failed: {e}") from e

    async def delete_file(self, storage_path: str) -> bool:
        """
        Delete file from local filesystem asynchronously.

        Args:
            storage_path: Full file path

        Returns:
            True if deleted, False if not found

        Raises:
            StorageError: If delete fails
        """
        try:
            file_path = Path(storage_path)

            if not file_path.exists():
                return False

            # Use asyncio to run blocking operation
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, file_path.unlink)

            logger.info(f"File deleted: {storage_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to delete file {storage_path}: {e}")
            raise StorageError(f"Delete failed: {e}") from e

    async def file_exists(self, storage_path: str) -> bool:
        """
        Check if file exists in local filesystem.

        Args:
            storage_path: Full file path

        Returns:
            True if file exists
        """
        return Path(storage_path).exists()

    async def get_presigned_url(
        self,
        storage_path: str,
        expiration_seconds: int = 3600
    ) -> str:
        """
        For local storage, return file:// URL.

        Args:
            storage_path: Full file path
            expiration_seconds: Ignored for local storage

        Returns:
            file:// URL
        """
        return f"file://{storage_path}"


# Factory function for dependency injection
def get_storage_service() -> IStorageService:
    """
    Get storage service based on configuration.

    Returns:
        Storage service instance

    Example:
        # In FastAPI endpoint
        storage: IStorageService = Depends(get_storage_service)

    Note:
        Currently returns AsyncLocalStorage. Can be extended to support
        S3, GCS, Azure Blob Storage by checking environment variables.
    """
    from crm_service.config import PDF_UPLOAD_DIR

    # TODO: Add S3/GCS support based on STORAGE_TYPE env var
    # storage_type = os.getenv("STORAGE_TYPE", "local")
    # if storage_type == "s3":
    #     return S3StorageService(...)

    return AsyncLocalStorage(base_dir=PDF_UPLOAD_DIR)
