"""
Tests for price service business logic
"""
import pytest
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, date

from app.services.price_service import PriceService
from app.models import Product, Retailer, Price


class TestPriceService:
    """Test suite for PriceService"""

    def test_get_latest_prices(
        self,
        db: Session,
        sample_product: Product,
        multiple_retailers: list[Retailer]
    ):
        """Test getting latest prices for all products"""
        # Create prices from different retailers
        for retailer in multiple_retailers:
            price = Price(
                product_id=sample_product.id,
                retailer_id=retailer.id,
                price=35000,
                stock_status="現貨",
                product_url="https://test.com/1"
            )
            db.add(price)
        db.commit()

        latest_prices = PriceService.get_latest_prices(db)

        assert len(latest_prices) > 0
        assert latest_prices[0].product.id == sample_product.id

    def test_calculate_price_change(self):
        """Test price change calculation logic"""
        # Test price increase
        change_ratio, status = PriceService.calculate_price_change(
            current_price=37000,
            previous_price=35000,
            official_price=36900
        )

        assert status == "上升"
        assert change_ratio is not None
        assert change_ratio > 0

        # Test price decrease
        change_ratio, status = PriceService.calculate_price_change(
            current_price=34000,
            previous_price=35000,
            official_price=36900
        )

        assert status == "下降"
        assert change_ratio is not None
        assert change_ratio < 0

        # Test no change
        change_ratio, status = PriceService.calculate_price_change(
            current_price=35000,
            previous_price=35000,
            official_price=36900
        )

        assert status == "價平"

    def test_find_lowest_prices(
        self,
        db: Session,
        sample_product: Product,
        multiple_retailers: list[Retailer]
    ):
        """Test finding the lowest price among retailers"""
        # Create prices with different amounts
        prices_data = [36000, 35000, 37000, 35500]

        for i, retailer in enumerate(multiple_retailers):
            price = Price(
                product_id=sample_product.id,
                retailer_id=retailer.id,
                price=prices_data[i],
                stock_status="現貨",
                product_url=f"https://test.com/{i}"
            )
            db.add(price)
        db.commit()

        results = PriceService.find_lowest_prices(db)

        assert len(results) > 0
        lowest_result = results[0]
        assert lowest_result["lowest_price"] == min(prices_data)
        assert lowest_result["savings"] == sample_product.official_price - min(prices_data)

    def test_get_price_changes(
        self,
        db: Session,
        sample_product: Product,
        sample_retailer: Retailer
    ):
        """Test getting price changes between dates"""
        today = date.today()
        yesterday = today - timedelta(days=1)

        # Create yesterday's price
        yesterday_price = Price(
            product_id=sample_product.id,
            retailer_id=sample_retailer.id,
            price=36000,
            stock_status="現貨",
            product_url="https://test.com/1",
            scraped_at=datetime.combine(yesterday, datetime.min.time())
        )
        db.add(yesterday_price)

        # Create today's price
        today_price = Price(
            product_id=sample_product.id,
            retailer_id=sample_retailer.id,
            price=35000,
            stock_status="現貨",
            product_url="https://test.com/2",
            scraped_at=datetime.combine(today, datetime.min.time())
        )
        db.add(today_price)
        db.commit()

        changes = PriceService.get_price_changes(db, today)

        assert len(changes) > 0
        assert changes[0].current_price == 35000
        assert changes[0].previous_price == 36000
        assert changes[0].status == "下降"

    def test_calculate_price_change_no_previous(self):
        """Test price change when there's no previous price"""
        change_ratio, status = PriceService.calculate_price_change(
            current_price=35000,
            previous_price=None,
            official_price=36900
        )

        assert change_ratio is None
        assert status == "價平"
