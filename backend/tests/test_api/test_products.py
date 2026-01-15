"""
Tests for product API endpoints
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Product


class TestProductsAPI:
    """Test suite for products endpoints"""

    def test_create_product_success(self, client: TestClient):
        """Test creating a new product"""
        payload = {
            "category": "iPhone",
            "model": "iPhone 15 Pro",
            "capacity": "256GB",
            "official_price": 36900
        }

        response = client.post("/api/products", json=payload)

        assert response.status_code == 200
        data = response.json()
        assert data["category"] == "iPhone"
        assert data["model"] == "iPhone 15 Pro"
        assert data["capacity"] == "256GB"
        assert data["official_price"] == 36900
        assert "id" in data

    def test_create_product_duplicate(self, client: TestClient, sample_product: Product):
        """Test creating a duplicate product returns error"""
        payload = {
            "category": sample_product.category,
            "model": sample_product.model,
            "capacity": sample_product.capacity,
            "official_price": 36900
        }

        response = client.post("/api/products", json=payload)

        # Should return 400 or 409 for duplicate
        assert response.status_code in [400, 409]

    def test_create_product_invalid_category(self, client: TestClient):
        """Test creating product with invalid category"""
        payload = {
            "category": "InvalidCategory",
            "model": "Test Product",
            "capacity": "256GB",
            "official_price": 10000
        }

        response = client.post("/api/products", json=payload)

        # Should return validation error
        assert response.status_code == 422

    def test_get_all_products(self, client: TestClient, multiple_products: list[Product]):
        """Test retrieving all products"""
        response = client.get("/api/products")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == len(multiple_products)

    def test_get_products_by_category(self, client: TestClient, multiple_products: list[Product]):
        """Test retrieving products filtered by category"""
        response = client.get("/api/products?category=iPhone")

        assert response.status_code == 200
        data = response.json()
        assert all(p["category"] == "iPhone" for p in data)

    def test_get_product_by_id(self, client: TestClient, sample_product: Product):
        """Test retrieving a specific product by ID"""
        response = client.get(f"/api/products/{sample_product.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sample_product.id
        assert data["model"] == sample_product.model

    def test_get_product_not_found(self, client: TestClient):
        """Test retrieving non-existent product"""
        response = client.get("/api/products/99999")

        assert response.status_code == 404

    def test_create_product_validation_negative_price(self, client: TestClient):
        """Test creating product with negative price"""
        payload = {
            "category": "iPhone",
            "model": "iPhone 15",
            "capacity": "128GB",
            "official_price": -1000
        }

        response = client.post("/api/products", json=payload)

        assert response.status_code == 422

    def test_create_product_missing_fields(self, client: TestClient):
        """Test creating product with missing required fields"""
        payload = {
            "category": "iPhone",
            "model": "iPhone 15"
            # Missing capacity and official_price
        }

        response = client.post("/api/products", json=payload)

        assert response.status_code == 422
