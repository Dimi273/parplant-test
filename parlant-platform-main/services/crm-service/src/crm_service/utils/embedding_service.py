"""Embedding service for generating Vietnamese text embeddings."""

import logging
from typing import Any

from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Service for generating text embeddings using Vietnamese document embedding model.

    Attributes:
        model: SentenceTransformer model instance
        model_name: Name of the embedding model
        embedding_dimension: Dimension of output embeddings
    """

    # Singleton instance
    _instance: "EmbeddingService | None" = None

    def __new__(cls, model_name: str = "dangvantuan/vietnamese-document-embedding") -> "EmbeddingService":
        """
        Implement singleton pattern to reuse model across requests.

        Args:
            model_name: HuggingFace model name

        Returns:
            Singleton instance of EmbeddingService
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, model_name: str = "dangvantuan/vietnamese-document-embedding") -> None:
        """
        Initialize embedding service with Vietnamese model.

        Args:
            model_name: HuggingFace model name (default: dangvantuan/vietnamese-document-embedding)

        Note:
            Model is loaded only once due to singleton pattern
        """
        # Only initialize once
        if self._initialized:
            return

        self.model_name = model_name
        self.embedding_dimension = 768  # vietnamese-document-embedding output dimension

        try:
            logger.info(f"Loading embedding model: {model_name}")
            self.model = SentenceTransformer(model_name)
            logger.info(
                f"Model loaded successfully. Dimension: {self.embedding_dimension}"
            )
            self._initialized = True

        except Exception as e:
            logger.error(f"Failed to load embedding model {model_name}: {e}")
            raise Exception(f"Could not load embedding model: {e}") from e

    def generate_embedding(self, text: str) -> list[float]:
        """
        Generate embedding vector for a single text.

        Args:
            text: Input text to embed

        Returns:
            List of floats representing the embedding vector (768 dimensions)

        Raises:
            ValueError: If text is empty
            Exception: If embedding generation fails
        """
        if not text or not text.strip():
            raise ValueError("Cannot generate embedding for empty text")

        try:
            # Generate embedding
            embedding = self.model.encode(
                text,
                convert_to_numpy=True,
                normalize_embeddings=True,  # Normalize for cosine similarity
            )

            # Convert to list of floats
            embedding_list = embedding.tolist()

            logger.debug(
                f"Generated embedding of dimension {len(embedding_list)} "
                f"for text: {text[:50]}..."
            )

            return embedding_list

        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise Exception(f"Embedding generation failed: {e}") from e

    def generate_embeddings_batch(
        self, texts: list[str], batch_size: int = 32
    ) -> list[list[float]]:
        """
        Generate embeddings for multiple texts efficiently.

        Args:
            texts: List of input texts
            batch_size: Batch size for processing (default: 32)

        Returns:
            List of embedding vectors

        Raises:
            ValueError: If texts list is empty
            Exception: If batch embedding generation fails
        """
        if not texts:
            raise ValueError("Cannot generate embeddings for empty text list")

        # Filter out empty texts
        valid_texts = [text for text in texts if text and text.strip()]

        if not valid_texts:
            raise ValueError("All texts are empty")

        try:
            logger.info(f"Generating embeddings for {len(valid_texts)} texts")

            # Generate embeddings in batches
            embeddings = self.model.encode(
                valid_texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=len(valid_texts) > 100,  # Show progress for large batches
            )

            # Convert to list of lists
            embeddings_list = [emb.tolist() for emb in embeddings]

            logger.info(
                f"Successfully generated {len(embeddings_list)} embeddings"
            )

            return embeddings_list

        except Exception as e:
            logger.error(f"Failed to generate batch embeddings: {e}")
            raise Exception(f"Batch embedding generation failed: {e}") from e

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

    def get_model_info(self) -> dict[str, Any]:
        """
        Get information about the loaded model.

        Returns:
            Dictionary containing model metadata
        """
        return {
            "model_name": self.model_name,
            "embedding_dimension": self.embedding_dimension,
            "max_sequence_length": self.model.max_seq_length,
            "tokenizer": self.model.tokenizer.__class__.__name__,
        }

    @classmethod
    def reset_instance(cls) -> None:
        """
        Reset singleton instance (useful for testing).

        Warning:
            This will clear the loaded model from memory
        """
        if cls._instance is not None:
            logger.warning("Resetting EmbeddingService singleton instance")
            cls._instance = None
