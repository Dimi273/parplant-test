"""Image preprocessing utilities for OCR quality improvement."""

import logging
from typing import Final

import cv2
import numpy as np
from PIL import Image, ImageEnhance

logger = logging.getLogger(__name__)


class OcrPreprocessingConfig:
    """
    OpenCV preprocessing parameters for OCR.

    These values are tuned for Vietnamese document processing.
    Reference: https://docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html
    """
    # Adaptive thresholding - separates text from background
    ADAPTIVE_THRESHOLD_MAX_VALUE: Final[int] = 255  # Binary white
    ADAPTIVE_THRESHOLD_BLOCK_SIZE: Final[int] = 11  # Must be odd, larger = more local
    ADAPTIVE_THRESHOLD_C: Final[int] = 2  # Constant subtracted from mean

    # Denoising - removes scanning artifacts
    DENOISE_H: Final[int] = 10  # Filter strength (higher = more smoothing)
    DENOISE_TEMPLATE_WINDOW: Final[int] = 7  # Pixel neighborhood for filtering
    DENOISE_SEARCH_WINDOW: Final[int] = 21  # Larger area for comparison

    # Image enhancement
    CONTRAST_FACTOR: Final[float] = 1.5
    SHARPNESS_FACTOR: Final[float] = 1.5


class ImagePreprocessor:
    """
    Preprocess images for better OCR accuracy.

    Uses PIL and OpenCV to enhance images before OCR processing.

    Attributes:
        config: Preprocessing configuration parameters
    """

    def __init__(
        self,
        config: OcrPreprocessingConfig = OcrPreprocessingConfig()
    ) -> None:
        """
        Initialize preprocessor with configuration.

        Args:
            config: Preprocessing configuration parameters
        """
        self.config = config
        logger.info("ImagePreprocessor initialized")

    def enhance_contrast(self, image: Image.Image) -> Image.Image:
        """
        Enhance image contrast.

        Args:
            image: PIL Image

        Returns:
            Contrast-enhanced image
        """
        enhancer = ImageEnhance.Contrast(image)
        return enhancer.enhance(self.config.CONTRAST_FACTOR)

    def enhance_sharpness(self, image: Image.Image) -> Image.Image:
        """
        Enhance image sharpness.

        Args:
            image: PIL Image

        Returns:
            Sharpened image
        """
        enhancer = ImageEnhance.Sharpness(image)
        return enhancer.enhance(self.config.SHARPNESS_FACTOR)

    def apply_adaptive_threshold(self, img_array: np.ndarray) -> np.ndarray:
        """
        Apply adaptive thresholding to separate text from background.

        Args:
            img_array: Grayscale image array

        Returns:
            Binary image array
        """
        return cv2.adaptiveThreshold(
            img_array,
            self.config.ADAPTIVE_THRESHOLD_MAX_VALUE,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            self.config.ADAPTIVE_THRESHOLD_BLOCK_SIZE,
            self.config.ADAPTIVE_THRESHOLD_C,
        )

    def denoise(self, img_array: np.ndarray) -> np.ndarray:
        """
        Remove noise from image using Non-local Means Denoising.

        Args:
            img_array: Grayscale image array

        Returns:
            Denoised image array
        """
        return cv2.fastNlMeansDenoising(
            img_array,
            None,
            self.config.DENOISE_H,
            self.config.DENOISE_TEMPLATE_WINDOW,
            self.config.DENOISE_SEARCH_WINDOW,
        )

    def preprocess(self, image: Image.Image) -> np.ndarray:
        """
        Full preprocessing pipeline for OCR.

        Pipeline steps:
            1. Enhance contrast
            2. Enhance sharpness
            3. Convert to grayscale
            4. Apply adaptive thresholding
            5. Denoise

        Args:
            image: PIL Image to preprocess

        Returns:
            Preprocessed numpy array ready for OCR

        Example:
            >>> preprocessor = ImagePreprocessor()
            >>> from PIL import Image
            >>> img = Image.open("document.jpg")
            >>> processed = preprocessor.preprocess(img)
            >>> # processed is ready for OCR
        """
        try:
            # Enhancement (PIL operations)
            image = self.enhance_contrast(image)
            image = self.enhance_sharpness(image)

            # Convert to numpy array
            img_array = np.array(image)

            # Convert to grayscale if RGB
            if len(img_array.shape) == 3:
                img_array = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)

            # Thresholding and denoising (OpenCV operations)
            img_array = self.apply_adaptive_threshold(img_array)
            img_array = self.denoise(img_array)

            logger.debug(
                f"Image preprocessed: shape={img_array.shape}, "
                f"dtype={img_array.dtype}"
            )
            return img_array

        except Exception as e:
            logger.warning(f"Preprocessing failed, using original: {e}")
            # Return original image as numpy array if preprocessing fails
            return np.array(image)
