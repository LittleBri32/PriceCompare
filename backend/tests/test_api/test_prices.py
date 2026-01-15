"""
Tests for price API endpoints
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.models import Product, Retailer, Price


class TestPricesAPI:
    """Test suite for prices endpoints"""

    def test_get_latest_prices(
        self,
        client: TestClient,
        sample_product: Product,
        sample_retailer: Retailer,
        sample_price: Price
    ):
        """Test retrieving latest prices for all products"""
        response = client.get("/api/prices/latest")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_get_latest_prices_by_category(
        self,
        client: TestClient,
        multiple_products: list[Product],
        multiple_retailers: list[Retailer],
        db: Session
    ):
        """Test retrieving latest prices filtered by category"""
        # Create some price records
        for product in multiple_products[:2]:  # Only iPhone products
            for retailer in multiple_retailers[:2]:
                price = Price(
                    product_id=product.id,
                    retailer_id=retailer.id,
                    price=35000,
                    stock_status="現貨",
                    product_url="https://test.com/product"
                )
                db.add(price)
        db.commit()

        response = client.get("/api/prices/latest?category=iPhone")

        assert response.status_code == 200
        data = response.json()
        # Should only return iPhone products
        for item in data:
            assert item["category"] == "iPhone"

    def test_get_price_history(
        self,
        client: TestClient,
        sample_product: Product,
        sample_retailer: Retailer,
        db: Session
    ):
        """Test retrieving price history for a product"""
        # Create multiple price records over time
        prices = [
            Price(
                product_id=sample_product.id,
                retailer_id=sample_retailer.id,
                price=36000,
                stock_status="現貨",
                product_url="https://test.com/1",
                scraped_at=datetime.utcnow() - timedelta(days=2)
            ),
            Price(
                product_id=sample_product.id,
                retailer_id=sample_retailer.id,
                price=35500,
                stock_status="現貨",
                product_url="https://test.com/2",
                scraped_at=datetime.utcnow() - timedelta(days=1)
            ),
            Price(
                product_id=sample_product.id,
                retailer_id=sample_retailer.id,
                price=35000,
                stock_status="現貨",
                product_url="https://test.com/3",
                scraped_at=datetime.utcnow()
            ),
        ]

        for price in prices:
            db.add(price)
        db.commit()

        response = client.get(
            f"/api/prices/history/{sample_product.id}/{sample_retailer.id}"
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 3

    def test_get_price_comparison(
        self,
        client: TestClient,
        sample_product: Product,
        multiple_retailers: list[Retailer],
        db: Session
    ):
        """Test price comparison across retailers"""
        # Create prices from different retailers
        for i, retailer in enumerate(multiple_retailers):
            price = Price(
                product_id=sample_product.id,
                retailer_id=retailer.id,
                price=35000 + (i * 500),  # Different prices
                stock_status="現貨",
                product_url=f"https://test.com/{i}"
            )
            db.add(price)
        db.commit()

        response = client.get(f"/api/prices/compare/{sample_product.id}")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == len(multiple_retailers)
