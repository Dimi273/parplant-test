"""PDF processing utility using PaddleOCR for Vietnamese text extraction."""

import logging
import traceback
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from paddleocr import PaddleOCR
from pdf2image import convert_from_path
from PIL import Image, ImageEnhance

from crm_service.config import (
    PDF_CONVERSION_DPI,
    POPPLER_PATH,
)
from crm_service.utils.exceptions import OcrExtractionError
from crm_service.utils.image_preprocessor import ImagePreprocessor
from crm_service.utils.ocr_strategy import MultiLanguageOcrProcessor

logger = logging.getLogger(__name__)


class PdfProcessor:
    """
    PDF processor using PaddleOCR for Vietnamese and multilingual text extraction.

    Attributes:
        ocr_processor: Multi-language OCR processor with fallback strategy
        preprocessor: Image preprocessing pipeline
    """

    def __init__(self) -> None:
        """
        Initialize OCR processor and image preprocessor.

        Uses strategy pattern for multi-language OCR with automatic fallback.
        """
        try:
            # Multi-language OCR processor (English → Vietnamese fallback)
            self.ocr_processor = MultiLanguageOcrProcessor()

            # Image preprocessor
            self.preprocessor = ImagePreprocessor()

            logger.info("PdfProcessor initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize PdfProcessor: {e}")
            raise OcrExtractionError(f"PDF processor initialization failed: {e}") from e

    def extract_text_from_pdf(self, file_path: str) -> list[dict[str, Any]]:
        """
        Extract text from PDF file using OCR with advanced preprocessing.

        Args:
            file_path: Path to the PDF file

        Returns:
            List of dictionaries containing:
                - page_number: int
                - text: str (extracted text from page)
                - coordinates: list (OCR bounding boxes)

        Raises:
            ValueError: If file does not exist or is not a valid PDF
            OcrExtractionError: If OCR processing fails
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
            # Convert PDF pages to images with configured DPI
            logger.info(f"Converting PDF to images with DPI={PDF_CONVERSION_DPI}...")
            images = convert_from_path(
                file_path, dpi=PDF_CONVERSION_DPI, poppler_path=POPPLER_PATH
            )
            logger.info(f"Converted PDF to {len(images)} images")

            # Process each page
            for page_num, image in enumerate(images, start=1):
                logger.info(f"Processing page {page_num}/{len(images)}")
                logger.info(f"Original image size: {image.size}, mode: {image.mode}")

                # Convert to numpy array
                img_array = np.array(image)
                logger.info(f"Image array shape: {img_array.shape}")

                # Use strategy pattern for multi-language OCR
                try:
                    logger.info(f"Running OCR on page {page_num}...")
                    ocr_result, lang_used = self.ocr_processor.extract(img_array)
                    logger.info(
                        f"Page {page_num} - OCR successful using {lang_used}, "
                        f"detected {len(ocr_result[0]) if ocr_result and ocr_result[0] else 0} lines"
                    )
                except OcrExtractionError as e:
                    logger.warning(f"Page {page_num} - All OCR strategies failed: {e}")
                    ocr_result = None
                    lang_used = "none"

                # Extract text and coordinates
                page_text = []
                coordinates = []

                if (
                    ocr_result
                    and isinstance(ocr_result, list)
                    and len(ocr_result) > 0
                    and ocr_result[0]
                ):
                    for line in ocr_result[0]:
                        if line and len(line) >= 2:
                            try:
                                # line format: [coordinates, (text, confidence)]
                                coords = line[0]
                                text = ""
                                confidence = 0.0

                                # Handle different OCR result formats
                                if (
                                    isinstance(line[1], (list, tuple))
                                    and len(line[1]) >= 2
                                ):
                                    text = str(line[1][0])
                                    confidence = float(line[1][1])
                                elif (
                                    isinstance(line[1], (list, tuple))
                                    and len(line[1]) == 1
                                ):
                                    text = str(line[1][0])
                                    confidence = 1.0
                                elif isinstance(line[1], str):
                                    text = line[1]
                                    confidence = 1.0
                                elif isinstance(line[1], dict):
                                    text = str(line[1].get("text", ""))
                                    confidence = float(
                                        line[1].get("confidence", 1.0)
                                    )
                                else:
                                    logger.warning(
                                        f"Unknown OCR line format: {type(line[1])}, "
                                        f"value: {line[1]}"
                                    )
                                    continue

                                if text and text.strip():
                                    page_text.append(text.strip())
                                    coordinates.append(
                                        {
                                            "text": text.strip(),
                                            "confidence": confidence,
                                            "bbox": coords,
                                        }
                                    )
                            except Exception as e:
                                logger.warning(
                                    f"Failed to parse OCR line: {e}, line: {line}"
                                )
                                continue

                # Combine all text from page
                combined_text = " ".join(page_text)

                if combined_text:
                    logger.info(
                        f"Page {page_num}: Extracted {len(page_text)} text lines, "
                        f"{len(combined_text)} chars"
                    )
                    logger.info(
                        f"Page {page_num}: Sample text (first 200 chars): "
                        f"{combined_text[:200]}"
                    )
                else:
                    logger.warning(f"Page {page_num}: No text extracted!")

                results.append(
                    {
                        "page_number": page_num,
                        "text": combined_text,
                        "coordinates": coordinates,
                    }
                )

            # Final summary
            total_text_chars = sum(len(r["text"]) for r in results)
            logger.info(
                f"Successfully processed {len(results)} pages, "
                f"extracted {total_text_chars} total characters"
            )

            return results

        except Exception as e:
            logger.error(
                f"OCR processing failed for {file_path}: {e}", exc_info=True
            )
            raise OcrExtractionError(
                f"Failed to extract text from PDF: {e}"
            ) from e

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

        logger.info(
            f"PDF validation passed: {file_path} ({file_size_mb:.2f}MB)"
        )
        return True
