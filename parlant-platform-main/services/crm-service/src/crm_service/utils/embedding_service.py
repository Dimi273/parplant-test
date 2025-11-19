"""Embedding service with async singleton and streaming support."""

import asyncio
import logging
from typing import AsyncIterator, Optional

import psutil
from sentence_transformers import SentenceTransformer
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from crm_service.config import (
    EMBEDDING_BATCH_SIZE,
    MODEL_LOAD_MAX_RETRIES,
    MODEL_LOAD_MIN_MEMORY_GB,
    MODEL_LOAD_RETRY_DELAY_SECONDS,
    POLICY_EMBEDDING_DIMENSION,
    POLICY_EMBEDDING_MODEL_NAME,
)
from crm_service.utils.exceptions import (
    EmbeddingGenerationError,
    InsufficientMemoryError,
    ModelLoadError,
)

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Thread-safe embedding service for async context.

    Features:
        - Async initialization with lazy loading
        - Retry logic for model loading
        - Memory checking before load
        - Streaming generation to avoid OOM

    Attributes:
        model_name: HuggingFace model name
        embedding_dimension: Output embedding dimension
        model: SentenceTransformer instance (None until initialized)
    """

    def __init__(self, model_name: str = POLICY_EMBEDDING_MODEL_NAME) -> None:
        """
        Initialize embedding service (lazy loading).

        Args:
            model_name: HuggingFace model name
        """
        self.model_name: str = model_name
        self.embedding_dimension: int = POLICY_EMBEDDING_DIMENSION
        self._initialized: bool = False
        self.model: Optional[SentenceTransformer] = None

    async def initialize(self) -> None:
        """
        Initialize model (called by module-level singleton getter).

        Raises:
            ModelLoadError: If model fails to load
            InsufficientMemoryError: If not enough memory
        """
        if self._initialized:
            return

        logger.info(f"Initializing embedding model: {self.model_name}")

        # Run CPU-bound model loading in thread pool
        loop = asyncio.get_event_loop()
        try:
            self.model = await loop.run_in_executor(
                None, self._load_model_with_retry
            )
            self._initialized = True
            logger.info("Model loaded successfully")

        except Exception as e:
            logger.error(f"Model initialization failed: {e}")
            raise

    @retry(
        stop=stop_after_attempt(MODEL_LOAD_MAX_RETRIES),
        wait=wait_exponential(
            multiplier=1, min=MODEL_LOAD_RETRY_DELAY_SECONDS, max=10
        ),
        retry=retry_if_exception_type(ModelLoadError),
    )
    def _load_model_with_retry(self) -> SentenceTransformer:
        """
        Load model with retry logic and memory checking.

        Returns:
            Loaded SentenceTransformer model

        Raises:
            InsufficientMemoryError: If not enough memory
            ModelLoadError: If model load fails
        """
        # Check available memory
        available_memory_gb = psutil.virtual_memory().available / (1024**3)

        if available_memory_gb < MODEL_LOAD_MIN_MEMORY_GB:
            raise InsufficientMemoryError(
                available_gb=available_memory_gb,
                required_gb=MODEL_LOAD_MIN_MEMORY_GB,
            )

        logger.info(
            f"Loading model with {available_memory_gb:.2f}GB available memory"
        )

        try:
            model = SentenceTransformer(
                self.model_name,
                trust_remote_code=True,
                device="cpu",  # Explicit device for consistency
            )
            return model

        except Exception as e:
            logger.error(f"Model instantiation failed: {e}")
            raise ModelLoadError(f"Failed to load model: {e}") from e

    async def generate_embedding(self, text: str) -> list[float]:
        """
        Generate embedding for single text.

        Args:
            text: Input text

        Returns:
            Embedding vector (768 dimensions)

        Raises:
            ValueError: If text is empty
            EmbeddingGenerationError: If generation fails
        """
        if not text or not text.strip():
            raise ValueError("Cannot generate embedding for empty text")

        await self.initialize()

        try:
            loop = asyncio.get_event_loop()
            embedding = await loop.run_in_executor(
                None, self._encode_single, text
            )
            return embedding.tolist()

        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            raise EmbeddingGenerationError(
                f"Failed to generate embedding: {e}"
            ) from e

    def _encode_single(self, text: str):
        """Synchronous encoding for executor."""
        return self.model.encode(
            text, convert_to_numpy=True, normalize_embeddings=True
        )

    async def generate_embeddings_batch(
        self, texts: list[str], batch_size: int = EMBEDDING_BATCH_SIZE
    ) -> list[list[float]]:
        """
        Generate embeddings for multiple texts.

        Args:
            texts: List of input texts
            batch_size: Batch size for processing

        Returns:
            List of embedding vectors

        Raises:
            ValueError: If texts list is empty
            EmbeddingGenerationError: If generation fails
        """
        if not texts:
            raise ValueError("Cannot generate embeddings for empty text list")

        # Filter empty texts
        valid_texts = [t for t in texts if t and t.strip()]
        if not valid_texts:
            raise ValueError("All texts are empty")

        await self.initialize()

        try:
            logger.info(f"Generating embeddings for {len(valid_texts)} texts")

            loop = asyncio.get_event_loop()
            embeddings = await loop.run_in_executor(
                None, self._encode_batch, valid_texts, batch_size
            )

            embeddings_list = [emb.tolist() for emb in embeddings]
            logger.info(f"Generated {len(embeddings_list)} embeddings")

            return embeddings_list

        except Exception as e:
            logger.error(f"Batch embedding generation failed: {e}")
            raise EmbeddingGenerationError(
                f"Failed to generate batch embeddings: {e}"
            ) from e

    def _encode_batch(self, texts: list[str], batch_size: int):
        """Synchronous batch encoding for executor."""
        return self.model.encode(
            texts,
            batch_size=batch_size,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=len(texts) > 100,
        )

    async def generate_embeddings_streaming(
        self, texts: list[str], batch_size: int = EMBEDDING_BATCH_SIZE
    ) -> AsyncIterator[list[float]]:
        """
        Generate embeddings with streaming to avoid OOM.

        Args:
            texts: List of input texts
            batch_size: Batch size for processing

        Yields:
            Individual embedding vectors

        Raises:
            EmbeddingGenerationError: If generation fails
        """
        await self.initialize()

        loop = asyncio.get_event_loop()

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]

            try:
                # Process batch in executor
                embeddings = await loop.run_in_executor(
                    None, self._encode_batch, batch, batch_size
                )

                # Yield individual embeddings
                for emb in embeddings:
                    yield emb.tolist()

            except Exception as e:
                logger.error(f"Streaming embedding failed at batch {i}: {e}")
                raise EmbeddingGenerationError(
                    f"Streaming failed: {e}"
                ) from e

    def compute_similarity(
        self, embedding1: list[float], embedding2: list[float]
    ) -> float:
        """
        Compute cosine similarity between two embeddings.

        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector

        Returns:
            Similarity score between 0 and 1

        Raises:
            ValueError: If embeddings have different dimensions
        """
        if len(embedding1) != len(embedding2):
            raise ValueError(
                f"Embedding dimensions do not match: "
                f"{len(embedding1)} vs {len(embedding2)}"
            )

        # Compute dot product (embeddings are already normalized)
        similarity = sum(a * b for a, b in zip(embedding1, embedding2))

        return float(similarity)

    def get_model_info(self) -> dict:
        """
        Get information about loaded model.

        Returns:
            Dictionary containing model metadata
        """
        return {
            "model_name": self.model_name,
            "embedding_dimension": self.embedding_dimension,
            "initialized": self._initialized,
            "max_sequence_length": (
                self.model.max_seq_length if self._initialized else None
            ),
        }


# Module-level singleton with async lock
_embedding_service_instance: Optional[EmbeddingService] = None
_init_lock: asyncio.Lock = asyncio.Lock()


def get_embedding_service() -> EmbeddingService:
    """
    Get or create embedding service singleton (synchronous).

    Returns:
        EmbeddingService instance (not yet initialized)

    Note:
        Call await service.initialize() before use, or use
        get_initialized_embedding_service() for async context.
    """
    global _embedding_service_instance

    if _embedding_service_instance is None:
        _embedding_service_instance = EmbeddingService()

    return _embedding_service_instance


async def get_initialized_embedding_service() -> EmbeddingService:
    """
    Get initialized embedding service (for FastAPI Depends).

    Uses async lock to ensure thread-safe initialization.

    Returns:
        Initialized EmbeddingService

    Example:
        service = await get_initialized_embedding_service()
        embedding = await service.generate_embedding("text")
    """
    global _embedding_service_instance

    if _embedding_service_instance is None:
        async with _init_lock:
            # Double-check locking
            if _embedding_service_instance is None:
                _embedding_service_instance = EmbeddingService()
                await _embedding_service_instance.initialize()
    elif not _embedding_service_instance._initialized:
        async with _init_lock:
            if not _embedding_service_instance._initialized:
                await _embedding_service_instance.initialize()

    return _embedding_service_instance
