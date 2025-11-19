"""CRM Service Configuration."""

import os
from typing import Final

# Environment
ENVIRONMENT: Final[str] = os.getenv("ENVIRONMENT", "development")
LOG_LEVEL: Final[str] = os.getenv("LOG_LEVEL", "INFO").upper()

# CORS
ALLOWED_ORIGINS: Final[list[str]] = os.getenv(
    "ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:8000"
).split(",")

# API Configuration
API_TITLE: Final[str] = "CRM Service"
API_VERSION: Final[str] = "0.1.0"
API_DESCRIPTION: Final[str] = (
    "Multi-tenant customer relationship management service with support for "
    "customers, orders, interactions, tickets, carts, and customer journeys."
)

# Pagination defaults
DEFAULT_PAGE_SIZE: Final[int] = 20
MAX_PAGE_SIZE: Final[int] = 100
DEFAULT_PAGE: Final[int] = 1

# Customer configuration
CUSTOMER_SCORING_MODEL_PATH: Final[str] = os.getenv(
    "CUSTOMER_SCORING_MODEL_PATH", "models/customer_ranking.pkl"
)
CHURN_PREDICTION_MODEL_PATH: Final[str] = os.getenv(
    "CHURN_PREDICTION_MODEL_PATH", "models/churn_prediction.pkl"
)

# Sentiment analysis configuration
SENTIMENT_MODEL_NAME: Final[str] = "distilbert-base-uncased-finetuned-sst-2-english"
SENTIMENT_SCORE_THRESHOLD_POSITIVE: Final[float] = 0.7
SENTIMENT_SCORE_THRESHOLD_NEGATIVE: Final[float] = 0.3

# Text embedding configuration
EMBEDDING_MODEL_NAME: Final[str] = "all-MiniLM-L6-v2"
EMBEDDING_DIMENSION: Final[int] = 384

# Policy Document configuration
PDF_UPLOAD_DIR: Final[str] = os.getenv(
    "PDF_UPLOAD_DIR", "uploads/policy_documents"
)
MAX_PDF_FILE_SIZE_MB: Final[int] = int(os.getenv("MAX_PDF_FILE_SIZE_MB", "50"))
MAX_PDF_FILE_SIZE: Final[int] = MAX_PDF_FILE_SIZE_MB * 1024 * 1024  # Convert to bytes
CHUNK_SIZE: Final[int] = int(os.getenv("CHUNK_SIZE", "512"))
CHUNK_OVERLAP: Final[int] = int(os.getenv("CHUNK_OVERLAP", "50"))
POLICY_EMBEDDING_MODEL_NAME: Final[str] = os.getenv(
    "POLICY_EMBEDDING_MODEL_NAME", "dangvantuan/vietnamese-document-embedding"
)
POLICY_EMBEDDING_DIMENSION: Final[int] = 768  # vietnamese-document-embedding dimension

# Policy document types
POLICY_DOCUMENT_TYPES: Final[list[str]] = [
    "PURCHASE_POLICY",
    "RETURN_POLICY",
    "EXCHANGE_POLICY",
]

# Memory Management for Large Documents
LARGE_PDF_PAGE_THRESHOLD: Final[int] = int(
    os.getenv("LARGE_PDF_PAGE_THRESHOLD", "100")
)
# Documents exceeding this threshold use streaming mode to prevent OOM

# OCR Configuration - OpenCV preprocessing parameters
class OcrPreprocessingConfig:
    """
    OpenCV preprocessing parameters for OCR quality improvement.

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
    CONTRAST_ENHANCEMENT: Final[float] = 1.5
    SHARPNESS_ENHANCEMENT: Final[float] = 1.5

# PDF Processing Configuration
POPPLER_PATH: Final[str] = os.getenv(
    "POPPLER_PATH",
    "/usr/bin" if os.name == "posix" else r"C:\Program Files\poppler\bin"
)
PDF_CONVERSION_DPI: Final[int] = int(os.getenv("PDF_CONVERSION_DPI", "300"))

# Text Chunking Configuration
SENTENCE_BOUNDARY_SEARCH_RATIO: Final[float] = 0.2  # Search last 20% for sentence end

# Process Pool Configuration
MAX_PROCESS_WORKERS: Final[int] = int(os.getenv("MAX_PROCESS_WORKERS", "4"))

# Batch Processing Configuration
EMBEDDING_BATCH_SIZE: Final[int] = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))
DB_BATCH_INSERT_SIZE: Final[int] = 100  # Batch insert chunks every N records

# Model Loading and Retry Configuration
MODEL_LOAD_MAX_RETRIES: Final[int] = 3
MODEL_LOAD_RETRY_DELAY_SECONDS: Final[int] = 2
MODEL_LOAD_MIN_MEMORY_GB: Final[float] = 2.0  # Minimum memory required for model

# Document Processing Status
PROCESSING_STATUS_PENDING: Final[str] = "PENDING"
PROCESSING_STATUS_PROCESSING: Final[str] = "PROCESSING"
PROCESSING_STATUS_COMPLETED: Final[str] = "COMPLETED"
PROCESSING_STATUS_FAILED: Final[str] = "FAILED"

# SLA configuration (in hours)
SLA_RESPONSE_TIME_HOURS: Final[dict[str, int]] = {
    "CRITICAL": 1,
    "HIGH": 4,
    "MEDIUM": 8,
    "LOW": 24,
}

SLA_RESOLUTION_TIME_HOURS: Final[dict[str, int]] = {
    "CRITICAL": 4,
    "HIGH": 24,
    "MEDIUM": 48,
    "LOW": 72,
}

# Cart configuration
ABANDONED_CART_THRESHOLD_HOURS: Final[int] = 24
CART_RECOVERY_EMAIL_DELAY_HOURS: Final[int] = 2
MAX_CART_ITEMS: Final[int] = 1000

# Journey configuration
JOURNEY_PHASE_THRESHOLDS: Final[dict[str, dict[str, int]]] = {
    "AWARENESS": {"min_interactions": 1},
    "CONSIDERATION": {"min_interactions": 3, "view_products": True},
    "DECISION": {"min_interactions": 5, "add_to_cart": True},
    "RETENTION": {"min_purchases": 1},
    "LOYALTY": {"min_purchases": 3, "total_revenue_threshold": 1000},
}

# Analytics configuration
ANALYTICS_AGGREGATION_WINDOW_DAYS: Final[int] = 30
COHORT_ANALYSIS_WINDOW_DAYS: Final[int] = 90
REVENUE_FORECAST_WINDOW_DAYS: Final[int] = 30

# Order configuration
ORDER_PROCESSING_TIMEOUT_SECONDS: Final[int] = 60
PAYMENT_RETRY_ATTEMPTS: Final[int] = 3
PAYMENT_RETRY_DELAY_SECONDS: Final[int] = 5

# Interaction configuration
INTERACTION_BATCH_SIZE: Final[int] = 100
INTERACTION_ARCHIVAL_DAYS: Final[int] = 365

# Feature flags
ENABLE_SENTIMENT_ANALYSIS: Final[bool] = (
    os.getenv("ENABLE_SENTIMENT_ANALYSIS", "true").lower() == "true"
)
ENABLE_CHURN_PREDICTION: Final[bool] = (
    os.getenv("ENABLE_CHURN_PREDICTION", "true").lower() == "true"
)
ENABLE_CUSTOMER_RANKING: Final[bool] = (
    os.getenv("ENABLE_CUSTOMER_RANKING", "true").lower() == "true"
)
ENABLE_ANALYTICS: Final[bool] = os.getenv("ENABLE_ANALYTICS", "true").lower() == "true"

# Cache configuration (Redis)
REDIS_URL: Final[str] = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CACHE_TTL_SECONDS: Final[int] = 3600
CACHE_KEY_PREFIX: Final[str] = "crm_service:"

# Timeout configuration
DATABASE_QUERY_TIMEOUT_SECONDS: Final[int] = 60
API_REQUEST_TIMEOUT_SECONDS: Final[int] = 30
EXTERNAL_API_TIMEOUT_SECONDS: Final[int] = 10

# JWT configuration
JWT_SECRET_KEY: Final[str] = os.getenv(
    "JWT_SECRET_KEY",
    "your-secret-key-change-in-production-min-32-chars-long-for-security",
)
JWT_ALGORITHM: Final[str] = os.getenv("JWT_ALGORITHM", "HS256")
