"""
Tests for custom exception handling
"""
import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import (
    AppException,
    ResourceNotFoundException,
    ValidationException,
    ScraperException
)


class TestExceptions:
    """Test suite for exception classes"""

    def test_app_exception_creation(self):
        """Test creating base AppException"""
        exc = AppException(
            message="Test error",
            status_code=500,
            details={"key": "value"}
        )

        assert exc.message == "Test error"
        assert exc.status_code == 500
        assert exc.details["key"] == "value"

    def test_resource_not_found_exception(self):
        """Test ResourceNotFoundException"""
        exc = ResourceNotFoundException(resource="Product", identifier=123)

        assert "Product" in exc.message
        assert "123" in exc.message
        assert exc.status_code == 404

    def test_validation_exception(self):
        """Test ValidationException"""
        exc = ValidationException(
            message="Invalid input",
            details={"field": "price", "error": "must be positive"}
        )

        assert exc.message == "Invalid input"
        assert exc.status_code == 422
        assert exc.details["field"] == "price"

    def test_scraper_exception(self):
        """Test ScraperException"""
        exc = ScraperException(
            retailer="MOMO",
            message="Failed to fetch page",
            details={"url": "https://momo.com"}
        )

        assert "MOMO" in exc.message
        assert exc.status_code == 503
        assert exc.details["retailer"] == "MOMO"

    def test_exception_handler_response(self, client: TestClient):
        """Test that exception handlers return proper JSON response"""
        # Test 404 error
        response = client.get("/api/products/99999")

        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["success"] is False

    def test_validation_error_response(self, client: TestClient):
        """Test validation error response format"""
        # Send invalid product data
        response = client.post("/api/products", json={
            "category": "InvalidCategory",
            "model": "Test"
        })

        assert response.status_code == 422
        data = response.json()
        assert "error" in data
        assert data["success"] is False
        assert "request_id" in data["error"]
