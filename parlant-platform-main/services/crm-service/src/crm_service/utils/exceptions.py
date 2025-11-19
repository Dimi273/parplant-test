"""Custom exceptions for policy document processing."""


class PolicyDocumentError(Exception):
    """Base exception for policy document errors."""

    pass


class ModelLoadError(PolicyDocumentError):
    """Raised when ML model fails to load."""

    pass


class OcrExtractionError(PolicyDocumentError):
    """Raised when OCR text extraction fails."""

    pass


class EmbeddingGenerationError(PolicyDocumentError):
    """Raised when embedding generation fails."""

    pass


class StorageError(PolicyDocumentError):
    """Raised when file storage operations fail."""

    pass


class InsufficientMemoryError(ModelLoadError):
    """Raised when insufficient memory for model loading."""

    def __init__(self, available_gb: float, required_gb: float) -> None:
        """
        Initialize insufficient memory error.

        Args:
            available_gb: Available memory in GB
            required_gb: Required memory in GB
        """
        self.available_gb = available_gb
        self.required_gb = required_gb
        super().__init__(
            f"Insufficient memory: {available_gb:.2f}GB available, "
            f"{required_gb:.2f}GB required"
        )
