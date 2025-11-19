"""OCR strategy pattern for multi-language support."""

import logging
from abc import ABC, abstractmethod
from typing import Any, Optional

import numpy as np
from paddleocr import PaddleOCR

from crm_service.utils.exceptions import OcrExtractionError

logger = logging.getLogger(__name__)


class IOcrStrategy(ABC):
    """Abstract OCR strategy interface."""

    @abstractmethod
    def extract(self, img_array: np.ndarray) -> Optional[list]:
        """
        Extract text from image.

        Args:
            img_array: Preprocessed image array

        Returns:
            OCR result in PaddleOCR format, or None if failed
        """
        pass

    @abstractmethod
    def get_language_name(self) -> str:
        """Get language name for logging."""
        pass


class VietnameseOcrStrategy(IOcrStrategy):
    """Vietnamese OCR strategy using PaddleOCR."""

    def __init__(self):
        """Initialize Vietnamese OCR engine."""
        self.ocr = PaddleOCR(use_angle_cls=True, lang="vi")
        logger.info("Vietnamese OCR strategy initialized")

    def extract(self, img_array: np.ndarray) -> Optional[list]:
        """
        Extract Vietnamese text.

        Args:
            img_array: Preprocessed image array

        Returns:
            OCR result or None if extraction fails
        """
        try:
            result = self.ocr.ocr(img_array)
            return result
        except Exception as e:
            logger.warning(f"Vietnamese OCR failed: {e}")
            return None

    def get_language_name(self) -> str:
        """Return language name."""
        return "Vietnamese"


class EnglishOcrStrategy(IOcrStrategy):
    """English OCR strategy using PaddleOCR."""

    def __init__(self):
        """Initialize English OCR engine."""
        self.ocr = PaddleOCR(use_angle_cls=True, lang="en")
        logger.info("English OCR strategy initialized")

    def extract(self, img_array: np.ndarray) -> Optional[list]:
        """
        Extract English text.

        Args:
            img_array: Preprocessed image array

        Returns:
            OCR result or None if extraction fails
        """
        try:
            result = self.ocr.ocr(img_array)
            return result
        except Exception as e:
            logger.warning(f"English OCR failed: {e}")
            return None

    def get_language_name(self) -> str:
        """Return language name."""
        return "English"


class MultiLanguageOcrProcessor:
    """
    OCR processor with fallback strategy.

    Tries multiple OCR strategies in order until one succeeds.

    Attributes:
        strategies: List of OCR strategies to try in order
    """

    def __init__(self, strategies: Optional[list[IOcrStrategy]] = None):
        """
        Initialize multi-language processor.

        Args:
            strategies: List of OCR strategies to try in order.
                       Defaults to [English, Vietnamese]
        """
        if strategies is None:
            strategies = [
                EnglishOcrStrategy(),
                VietnameseOcrStrategy(),
            ]
        self.strategies = strategies
        logger.info(
            f"MultiLanguageOcrProcessor initialized with "
            f"{len(strategies)} strategies"
        )

    def _is_valid_result(self, result: Any) -> bool:
        """
        Check if OCR result contains valid text.

        Args:
            result: OCR result to validate

        Returns:
            True if result is valid, False otherwise
        """
        if result is None:
            return False
        if not isinstance(result, (list, tuple)) or len(result) == 0:
            return False
        if result[0] is None:
            return False
        if not isinstance(result[0], (list, tuple)) or len(result[0]) == 0:
            return False
        return True

    def extract(self, img_array: np.ndarray) -> tuple[list, str]:
        """
        Try OCR strategies in order until one succeeds.

        Args:
            img_array: Preprocessed image array

        Returns:
            Tuple of (ocr_result, language_used)

        Raises:
            OcrExtractionError: If all strategies fail

        Example:
            >>> processor = MultiLanguageOcrProcessor()
            >>> img_array = np.array(image)
            >>> result, lang = processor.extract(img_array)
            >>> print(f"Extracted text using {lang} OCR")
        """
        for strategy in self.strategies:
            lang_name = strategy.get_language_name()
            logger.info(f"Trying {lang_name} OCR...")

            try:
                result = strategy.extract(img_array)

                if self._is_valid_result(result):
                    logger.info(f"{lang_name} OCR succeeded")
                    return result, lang_name
                else:
                    logger.warning(f"{lang_name} OCR returned empty result")

            except Exception as e:
                logger.warning(f"{lang_name} OCR exception: {e}")
                continue

        raise OcrExtractionError("All OCR strategies failed")
