"""Structured logging for monitoring and observability."""

import logging
import sys
import traceback
from datetime import datetime
from enum import Enum
from typing import Any, Optional

from parlant_platform_common.multi_tenancy.context import TenantContext
from pydantic import BaseModel


class LogLevel(str, Enum):
    """Standard log levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogCategory(str, Enum):
    """Log categories for filtering and monitoring."""

    AUTH = "auth"
    DATABASE = "database"
    API = "api"
    BUSINESS_LOGIC = "business_logic"
    SECURITY = "security"
    PERFORMANCE = "performance"
    EXTERNAL_SERVICE = "external_service"
    SYSTEM = "system"


class LogRecord(BaseModel):
    """Structured log record with context."""

    timestamp: str
    level: str
    logger: str
    message: str
    category: Optional[str] = None
    tenant_id: Optional[str] = None
    user_id: Optional[str] = None
    context: Optional[dict[str, Any]] = None


class StructuredLogger:
    """Object-oriented structured logger for JSON-formatted log output."""

    def __init__(self, name: str, level: LogLevel = LogLevel.INFO):
        """
        Initialize structured logger.

        Args:
            name: Logger name (typically module name)
            level: Minimum log level to capture
        """
        self.name = name
        self.level = level
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level.value)

        # Set up JSON formatter if no handlers exist
        if not self.logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            handler.setFormatter(logging.Formatter("%(message)s"))
            self.logger.addHandler(handler)

    def _build_log_record(
        self,
        level: LogLevel,
        message: str,
        category: Optional[LogCategory] = None,
        **context: Any,
    ) -> LogRecord:
        """
        Build a structured log record.

        Args:
            level: Log level
            message: Log message
            category: Log category for filtering
            **context: Additional context fields

        Returns:
            LogRecord containing structured log data
        """
        # Get tenant and user context if available
        tenant_id = TenantContext.get_tenant_id()
        user_id = TenantContext.get_user_id()

        # Build LogRecord Pydantic model
        record = LogRecord(
            timestamp=datetime.utcnow().isoformat(),
            level=level.value,
            logger=self.name,
            message=message,
            category=category.value if category else None,
            tenant_id=tenant_id,
            user_id=user_id,
            context=context if context else None,
        )

        return record

    def _log(
        self,
        level: LogLevel,
        message: str,
        category: Optional[LogCategory] = None,
        **context: Any,
    ) -> None:
        """
        Internal logging method.

        Args:
            level: Log level
            message: Log message
            category: Log category
            **context: Additional context
        """
        record = self._build_log_record(level, message, category, **context)
        log_message = record.model_dump_json()

        getattr(self.logger, level.value.lower())(log_message)

    def debug(
        self,
        message: str,
        category: Optional[LogCategory] = None,
        **context: Any,
    ) -> None:
        """
        Log a debug message.

        Args:
            message: Log message
            category: Log category
            **context: Additional context fields
        """
        self._log(LogLevel.DEBUG, message, category, **context)

    def info(
        self,
        message: str,
        category: Optional[LogCategory] = None,
        **context: Any,
    ) -> None:
        """
        Log an info message.

        Args:
            message: Log message
            category: Log category
            **context: Additional context fields
        """
        self._log(LogLevel.INFO, message, category, **context)

    def warning(
        self,
        message: str,
        category: Optional[LogCategory] = None,
        **context: Any,
    ) -> None:
        """
        Log a warning message.

        Args:
            message: Log message
            category: Log category
            **context: Additional context fields
        """
        self._log(LogLevel.WARNING, message, category, **context)

    def error(
        self,
        message: str,
        category: Optional[LogCategory] = None,
        exc_info: bool = False,
        **context: Any,
    ) -> None:
        """
        Log an error message.

        Args:
            message: Log message
            category: Log category
            exc_info: Include exception information
            **context: Additional context fields
        """
        if exc_info:
            context["exception"] = traceback.format_exc()

        self._log(LogLevel.ERROR, message, category, **context)

    def critical(
        self,
        message: str,
        category: Optional[LogCategory] = None,
        exc_info: bool = False,
        **context: Any,
    ) -> None:
        """
        Log a critical message.

        Args:
            message: Log message
            category: Log category
            exc_info: Include exception information
            **context: Additional context fields
        """
        if exc_info:
            context["exception"] = traceback.format_exc()

        self._log(LogLevel.CRITICAL, message, category, **context)

    def set_level(self, level: LogLevel) -> None:
        """
        Set the minimum log level.

        Args:
            level: New log level
        """
        self.level = level
        self.logger.setLevel(level.value)


class PerformanceLogger:
    """Logger for tracking performance metrics."""

    def __init__(self, logger: StructuredLogger):
        """
        Initialize performance logger.

        Args:
            logger: StructuredLogger instance to use for output
        """
        self.logger = logger

    def log_query(
        self,
        query: str,
        duration_ms: float,
        result_count: int = 0,
        **context: Any,
    ) -> None:
        """
        Log a database query execution.

        Args:
            query: SQL query string
            duration_ms: Query duration in milliseconds
            result_count: Number of results returned
            **context: Additional context
        """
        self.logger.debug(
            "Database query executed",
            category=LogCategory.PERFORMANCE,
            duration_ms=duration_ms,
            result_count=result_count,
            query=query,
            **context,
        )

    def log_api_request(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
        **context: Any,
    ) -> None:
        """
        Log an API request.

        Args:
            method: HTTP method
            path: Request path
            status_code: Response status code
            duration_ms: Request duration in milliseconds
            **context: Additional context
        """
        message = f"{method} {path}"
        self.logger.info(
            message,
            category=LogCategory.API,
            method=method,
            path=path,
            status_code=status_code,
            duration_ms=duration_ms,
            **context,
        )

    def log_slow_operation(
        self,
        operation: str,
        duration_ms: float,
        threshold_ms: float = 1000,
        **context: Any,
    ) -> None:
        """
        Log a slow operation.

        Args:
            operation: Operation name
            duration_ms: Operation duration in milliseconds
            threshold_ms: Threshold for warning
            **context: Additional context
        """
        is_slow = duration_ms > threshold_ms

        log_func = self.logger.warning if is_slow else self.logger.debug

        message = f"Operation completed (duration: {duration_ms}ms)"
        log_func(
            message,
            category=LogCategory.PERFORMANCE,
            operation=operation,
            duration_ms=duration_ms,
            threshold_ms=threshold_ms,
            **context,
        )


class SecurityLogger:
    """Logger for security-related events."""

    def __init__(self, logger: StructuredLogger):
        """
        Initialize security logger.

        Args:
            logger: StructuredLogger instance to use for output
        """
        self.logger = logger

    def log_authentication_attempt(
        self,
        user_id: str,
        success: bool,
        method: str = "password",
        **context: Any,
    ) -> None:
        """
        Log an authentication attempt.

        Args:
            user_id: User ID
            success: Whether authentication succeeded
            method: Authentication method
            **context: Additional context
        """
        is_success = success
        log_func = self.logger.info if is_success else self.logger.warning

        status = "successful" if is_success else "failed"
        message = f"Authentication attempt ({status})"
        log_func(
            message,
            category=LogCategory.SECURITY,
            user_id=user_id,
            method=method,
            success=success,
            **context,
        )

    def log_authorization_failure(
        self,
        user_id: str,
        action: str,
        reason: str,
        **context: Any,
    ) -> None:
        """
        Log an authorization failure.

        Args:
            user_id: User ID
            action: Action attempted
            reason: Reason for denial
            **context: Additional context
        """
        message = f"Authorization denied: {action}"
        self.logger.warning(
            message,
            category=LogCategory.SECURITY,
            user_id=user_id,
            action=action,
            reason=reason,
            **context,
        )

    def log_security_event(
        self,
        event: str,
        severity: str = "medium",
        **context: Any,
    ) -> None:
        """
        Log a security event.

        Args:
            event: Security event description
            severity: Event severity (low, medium, high, critical)
            **context: Additional context
        """
        level_map = {
            "low": LogLevel.INFO,
            "medium": LogLevel.WARNING,
            "high": LogLevel.ERROR,
            "critical": LogLevel.CRITICAL,
        }
        level = level_map.get(severity, LogLevel.WARNING)

        log_func = getattr(self.logger, level.value.lower())

        message = f"Security event: {event}"
        log_func(
            message,
            category=LogCategory.SECURITY,
            severity=severity,
            **context,
        )


class LoggerFactory:
    """Factory for creating loggers with consistent configuration."""

    _loggers: dict[str, StructuredLogger] = {}

    @classmethod
    def get_logger(cls, name: str, level: LogLevel = LogLevel.INFO) -> StructuredLogger:
        """
        Get or create a logger.

        Args:
            name: Logger name
            level: Log level

        Returns:
            StructuredLogger instance
        """
        if name not in cls._loggers:
            cls._loggers[name] = StructuredLogger(name, level)

        return cls._loggers[name]

    @classmethod
    def get_performance_logger(cls, name: str) -> PerformanceLogger:
        """
        Get a performance logger.

        Args:
            name: Logger name

        Returns:
            PerformanceLogger instance
        """
        return PerformanceLogger(cls.get_logger(f"{name}.performance"))

    @classmethod
    def get_security_logger(cls, name: str) -> SecurityLogger:
        """
        Get a security logger.

        Args:
            name: Logger name

        Returns:
            SecurityLogger instance
        """
        return SecurityLogger(cls.get_logger(f"{name}.security"))

    @classmethod
    def set_global_level(cls, level: LogLevel) -> None:
        """
        Set global log level for all loggers.

        Args:
            level: New log level
        """
        for logger in cls._loggers.values():
            logger.set_level(level)
