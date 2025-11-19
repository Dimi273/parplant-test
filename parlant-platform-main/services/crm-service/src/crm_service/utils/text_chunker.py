"""Text chunking utility for splitting documents into overlapping chunks."""

import logging
from typing import Any

from crm_service.config import SENTENCE_BOUNDARY_SEARCH_RATIO

logger = logging.getLogger(__name__)


class TextChunker:
    """
    Text chunker for splitting long text into overlapping chunks.

    Attributes:
        chunk_size: Maximum size of each chunk in characters
        chunk_overlap: Number of overlapping characters between chunks
    """

    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50) -> None:
        """
        Initialize text chunker.

        Args:
            chunk_size: Maximum chunk size in characters (default: 512)
            chunk_overlap: Overlap size in characters (default: 50)

        Raises:
            ValueError: If chunk_size <= chunk_overlap
        """
        if chunk_size <= chunk_overlap:
            raise ValueError(
                f"chunk_size ({chunk_size}) must be greater than "
                f"chunk_overlap ({chunk_overlap})"
            )

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        logger.info(
            f"TextChunker initialized: chunk_size={chunk_size}, "
            f"overlap={chunk_overlap}"
        )

    def chunk_text(
        self, text: str, metadata: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """
        Split text into overlapping chunks.

        Args:
            text: Text to be chunked
            metadata: Optional metadata to attach to each chunk

        Returns:
            List of dictionaries containing:
                - chunk_index: int (0-indexed chunk position)
                - chunk_text: str (chunk content)
                - char_start: int (start position in original text)
                - char_end: int (end position in original text)
                - metadata: dict (original metadata)

        Raises:
            ValueError: If text is empty
        """
        if not text or not text.strip():
            raise ValueError("Cannot chunk empty text")

        # Clean text (remove excessive whitespace)
        cleaned_text = " ".join(text.split())
        text_length = len(cleaned_text)

        logger.debug(f"Chunking text of length {text_length}")

        chunks = []
        start = 0
        chunk_index = 0

        while start < text_length:
            # Calculate end position for this chunk
            end = min(start + self.chunk_size, text_length)

            # Extract chunk
            chunk_text = cleaned_text[start:end]

            # Try to break at sentence boundary if not at end
            if end < text_length:
                # Look for sentence endings (., !, ?) in last portion of chunk
                search_start = max(
                    start,
                    end - int(self.chunk_size * SENTENCE_BOUNDARY_SEARCH_RATIO)
                )
                last_period = chunk_text.rfind(".", search_start - start)
                last_exclaim = chunk_text.rfind("!", search_start - start)
                last_question = chunk_text.rfind("?", search_start - start)

                # Use the last sentence boundary found
                boundary = max(last_period, last_exclaim, last_question)

                if boundary != -1:
                    # Break at sentence boundary
                    end = start + boundary + 1
                    chunk_text = cleaned_text[start:end]

            # Create chunk metadata
            chunk_data = {
                "chunk_index": chunk_index,
                "chunk_text": chunk_text.strip(),
                "char_start": start,
                "char_end": end,
                "metadata": metadata or {},
            }

            chunks.append(chunk_data)

            # Move start position for next chunk (with overlap)
            start = end - self.chunk_overlap
            chunk_index += 1

            # Prevent infinite loop
            if start >= text_length:
                break

        logger.info(
            f"Created {len(chunks)} chunks from text of length {text_length}"
        )

        return chunks

    def chunk_pages(
        self, pages: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """
        Chunk multiple pages while preserving page metadata.

        Args:
            pages: List of page dictionaries with 'page_number' and 'text' keys

        Returns:
            List of chunk dictionaries with page metadata included

        Raises:
            ValueError: If pages list is empty or invalid
        """
        if not pages:
            raise ValueError("Cannot chunk empty pages list")

        all_chunks = []
        global_chunk_index = 0

        for page in pages:
            page_number = page.get("page_number", 0)
            page_text = page.get("text", "")

            if not page_text.strip():
                logger.warning(f"Skipping empty page {page_number}")
                continue

            # Create metadata for this page
            page_metadata = {
                "page_number": page_number,
                "coordinates": page.get("coordinates", []),
            }

            # Chunk the page text
            page_chunks = self.chunk_text(page_text, page_metadata)

            # Update global chunk indices
            for chunk in page_chunks:
                chunk["chunk_index"] = global_chunk_index
                all_chunks.append(chunk)
                global_chunk_index += 1

        logger.info(
            f"Created {len(all_chunks)} total chunks from {len(pages)} pages"
        )

        return all_chunks

    def get_chunk_statistics(self, chunks: list[dict[str, Any]]) -> dict[str, Any]:
        """
        Calculate statistics about chunks.

        Args:
            chunks: List of chunk dictionaries

        Returns:
            Dictionary containing:
                - total_chunks: int
                - avg_chunk_size: float
                - min_chunk_size: int
                - max_chunk_size: int
                - total_characters: int
        """
        if not chunks:
            return {
                "total_chunks": 0,
                "avg_chunk_size": 0,
                "min_chunk_size": 0,
                "max_chunk_size": 0,
                "total_characters": 0,
            }

        chunk_sizes = [len(chunk["chunk_text"]) for chunk in chunks]

        stats = {
            "total_chunks": len(chunks),
            "avg_chunk_size": sum(chunk_sizes) / len(chunk_sizes),
            "min_chunk_size": min(chunk_sizes),
            "max_chunk_size": max(chunk_sizes),
            "total_characters": sum(chunk_sizes),
        }

        return stats
