"""PDF processing utility using PaddleOCR for Vietnamese text extraction."""

import logging
from pathlib import Path
from typing import Any

from paddleocr import PaddleOCR
from pdf2image import convert_from_path

logger = logging.getLogger(__name__)


class PdfProcessor:
    """
    PDF processor using PaddleOCR for Vietnamese text extraction.

    Attributes:
        ocr: PaddleOCR instance configured for Vietnamese language
    """

    def __init__(self) -> None:
        """
        Initialize PaddleOCR with Vietnamese language support.

        Uses GPU if available, falls back to CPU.
        """
        try:
            self.ocr = PaddleOCR(
                use_angle_cls=True,
                lang="vi",
                use_gpu=False,  # Set to True if GPU is available
                show_log=False,
            )
            logger.info("PaddleOCR initialized successfully for Vietnamese")
        except Exception as e:
            logger.error(f"Failed to initialize PaddleOCR: {e}")
            raise

    def extract_text_from_pdf(self, file_path: str) -> list[dict[str, Any]]:
        """
        Extract text from PDF file using OCR.

        Args:
            file_path: Path to the PDF file

        Returns:
            List of dictionaries containing:
                - page_number: int
                - text: str (extracted text from page)
                - coordinates: list (OCR bounding boxes)

        Raises:
            ValueError: If file does not exist or is not a valid PDF
            Exception: If OCR processing fails
        """
        pdf_path = Path(file_path)

        # Validate file exists and is PDF
        if not pdf_path.exists():
            raise ValueError(f"PDF file not found: {file_path}")

        if pdf_path.suffix.lower() != ".pdf":
            raise ValueError(f"File is not a PDF: {file_path}")

        logger.info(f"Processing PDF: {file_path}")
        results = []

        try:
            # Convert PDF pages to images
            images = convert_from_path(file_path)
            logger.info(f"Converted PDF to {len(images)} images")

            # Process each page
            for page_num, image in enumerate(images, start=1):
                logger.debug(f"Processing page {page_num}/{len(images)}")

                # Run OCR on the image
                ocr_result = self.ocr.ocr(image, cls=True)

                # Extract text and coordinates
                page_text = []
                coordinates = []

                if ocr_result and ocr_result[0]:
                    for line in ocr_result[0]:
                        if line:
                            # line format: [coordinates, (text, confidence)]
                            coords = line[0]
                            text = line[1][0]
                            confidence = line[1][1]

                            page_text.append(text)
                            coordinates.append(
                                {
                                    "text": text,
                                    "confidence": float(confidence),
                                    "bbox": coords,
                                }
                            )

                # Combine all text from page
                combined_text = " ".join(page_text)

                results.append(
                    {
                        "page_number": page_num,
                        "text": combined_text,
                        "coordinates": coordinates,
                    }
                )

                logger.debug(
                    f"Page {page_num}: extracted {len(page_text)} text lines"
                )

            logger.info(
                f"Successfully extracted text from {len(results)} pages"
            )
            return results

        except Exception as e:
            logger.error(f"OCR processing failed for {file_path}: {e}")
            raise Exception(f"Failed to extract text from PDF: {e}") from e

    def validate_pdf(self, file_path: str, max_size_mb: int = 50) -> bool:
        """
        Validate PDF file before processing.

        Args:
            file_path: Path to PDF file
            max_size_mb: Maximum allowed file size in MB

        Returns:
            True if valid, False otherwise

        Raises:
            ValueError: If validation fails with specific reason
        """
        pdf_path = Path(file_path)

        # Check existence
        if not pdf_path.exists():
            raise ValueError(f"File does not exist: {file_path}")

        # Check extension
        if pdf_path.suffix.lower() != ".pdf":
            raise ValueError(f"Not a PDF file: {file_path}")

        # Check file size
        file_size_mb = pdf_path.stat().st_size / (1024 * 1024)
        if file_size_mb > max_size_mb:
            raise ValueError(
                f"File too large: {file_size_mb:.2f}MB (max: {max_size_mb}MB)"
            )

        logger.info(f"PDF validation passed: {file_path} ({file_size_mb:.2f}MB)")
        return True
