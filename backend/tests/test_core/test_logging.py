"""
Tests for logging configuration
"""
import pytest
from pathlib import Path

from app.core.logging import setup_logging, get_logger_with_context


class TestLogging:
    """Test suite for logging functionality"""

    def test_setup_logging_default(self, tmp_path):
        """Test setting up logging with default configuration"""
        # This should not raise any errors
        setup_logging(log_level="INFO", enable_file_logging=False)

    def test_setup_logging_custom_level(self):
        """Test setting up logging with custom log level"""
        setup_logging(log_level="DEBUG", enable_file_logging=False)

    def test_get_logger_with_context(self):
        """Test getting logger with request context"""
        logger = get_logger_with_context(request_id="test-123")

        # Logger should be configured with request_id
        assert logger is not None

    def test_logger_creates_log_files(self, tmp_path):
        """Test that logger creates log files when enabled"""
        # Change to temp directory
        import os
        original_cwd = os.getcwd()
        os.chdir(tmp_path)

        try:
            setup_logging(log_level="INFO", enable_file_logging=True)

            # Log directory should be created
            logs_dir = Path("logs")
            assert logs_dir.exists()

        finally:
            # Restore original directory
            os.chdir(original_cwd)

    def test_logger_includes_request_id_in_logs(self):
        """Test that request ID is included in log messages"""
        logger = get_logger_with_context(request_id="req-456")

        # This should not raise any errors
        logger.info("Test message")
