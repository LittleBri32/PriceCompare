"""
Structured logging configuration with request ID tracking
"""
import sys
from pathlib import Path
from loguru import logger
from typing import Optional


def setup_logging(
    log_level: str = "INFO",
    log_format: Optional[str] = None,
    enable_file_logging: bool = True
) -> None:
    """
    Configure structured logging with Loguru

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_format: Custom log format string
        enable_file_logging: Whether to enable file logging
    """
    # Remove default handler
    logger.remove()

    # Default format with request ID support
    if log_format is None:
        log_format = (
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{extra[request_id]: <12}</cyan> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        )

    # Add console handler with colors
    logger.add(
        sys.stdout,
        format=log_format,
        level=log_level,
        colorize=True,
        backtrace=True,
        diagnose=True,
        enqueue=True,  # Thread-safe
    )

    if enable_file_logging:
        # Create logs directory if not exists
        logs_dir = Path("logs")
        logs_dir.mkdir(exist_ok=True)

        # Add rotating file handler for all logs
        logger.add(
            "logs/app_{time:YYYY-MM-DD}.log",
            format=log_format,
            level="INFO",
            rotation="00:00",  # Rotate at midnight
            retention="30 days",  # Keep logs for 30 days
            compression="zip",  # Compress old logs
            encoding="utf-8",
            enqueue=True,
        )

        # Add separate error log file
        logger.add(
            "logs/error_{time:YYYY-MM-DD}.log",
            format=log_format,
            level="ERROR",
            rotation="00:00",
            retention="90 days",  # Keep error logs longer
            compression="zip",
            encoding="utf-8",
            enqueue=True,
        )

    # Set default request_id for logs outside of request context
    logger.configure(extra={"request_id": "system"})

    logger.info(f"Logging configured with level: {log_level}")


def get_logger_with_context(request_id: str = "unknown"):
    """
    Get logger instance with request context

    Args:
        request_id: Request ID for tracking

    Returns:
        Logger instance with request_id in context
    """
    return logger.bind(request_id=request_id)
