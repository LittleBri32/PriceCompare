from typing import List, Dict, Optional, Tuple
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from loguru import logger

from ..models import Product, Retailer, Price
from ..schemas import PriceChange, ProductPriceComparison, RetailerPrice
from ..scrapers.momo import MOMOScraper
from ..scrapers.pchome import PChomeScraper
from ..scrapers.coupang import CoupangScraper
from ..scrapers.sogi import SOGIScraper
from ..utils.helpers import validate_price


class PriceService:
    """Service for price comparison and analysis"""

    @staticmethod
    def calculate_price_change(
        current_price: int,
        previous_price: Optional[int],
        official_price: int
    ) -> Tuple[Optional[float], str]:
        """
        Calculate price change ratio and status.

        Formula: (現價/官方售價) - (前一天價格/官方售價)

        Returns:
            (change_ratio, status)
            status: '上升' (increase), '下降' (decrease), '價平' (no change)
        """
        if not previous_price or official_price == 0:
            return None, "價平"

        current_ratio = current_price / official_price
        previous_ratio = previous_price / official_price
        change_ratio = current_ratio - previous_ratio

        if change_ratio > 0.001:  # Small threshold to avoid floating point issues
            status = "上升"  # Green
        elif change_ratio < -0.001:
            status = "下降"  # Red
        else:
            status = "價平"  # Neutral

        return change_ratio, status

    @staticmethod
    def get_latest_prices(db: Session) -> List[ProductPriceComparison]:
        """Get latest prices for all products across all retailers"""
        products = db.query(Product).all()
        results = []

        for product in products:
            # Get latest price for each retailer
            latest_prices = (
                db.query(Price)
                .filter(Price.product_id == product.id)
                .order_by(Price.scraped_at.desc())
                .all()
            )

            # Group by retailer and get most recent
            retailer_prices_dict = {}
            for price in latest_prices:
                if price.retailer_id not in retailer_prices_dict:
                    retailer_prices_dict[price.retailer_id] = price

            # Convert to RetailerPrice schema
            retailer_prices = []
            lowest_price = None
            lowest_retailer = None

            for price in retailer_prices_dict.values():
                retailer_price = RetailerPrice(
                    retailer_name=price.retailer.name,
                    price=price.price,
                    stock_status=price.stock_status,
                    product_url=price.product_url,
                    has_coupon=price.has_coupon,
                    cashback_note=price.cashback_note,
                    includes_accessories=price.includes_accessories,
                    scraped_at=price.scraped_at
                )
                retailer_prices.append(retailer_price)

                # Track lowest price
                if price.price and (lowest_price is None or price.price < lowest_price):
                    lowest_price = price.price
                    lowest_retailer = price.retailer.name

            results.append(ProductPriceComparison(
                product=product,
                prices=retailer_prices,
                lowest_price=lowest_price,
                lowest_retailer=lowest_retailer
            ))

        return results

    @staticmethod
    def get_price_changes(db: Session, target_date: date) -> List[PriceChange]:
        """
        Get price changes for a specific date compared to previous day.
        """
        products = db.query(Product).all()
        changes = []

        previous_date = target_date - timedelta(days=1)

        for product in products:
            # Get prices for target date
            current_prices = (
                db.query(Price)
                .filter(
                    and_(
                        Price.product_id == product.id,
                        func.date(Price.scraped_at) == target_date
                    )
                )
                .all()
            )

            # Get prices for previous date
            previous_prices = (
                db.query(Price)
                .filter(
                    and_(
                        Price.product_id == product.id,
                        func.date(Price.scraped_at) == previous_date
                    )
                )
                .all()
            )

            # Create dictionary for easy lookup
            prev_price_dict = {p.retailer_id: p.price for p in previous_prices}

            # Calculate changes
            for current_price in current_prices:
                prev_price = prev_price_dict.get(current_price.retailer_id)

                change_ratio, status = PriceService.calculate_price_change(
                    current_price.price,
                    prev_price,
                    product.official_price
                )

                price_change_value = None
                if prev_price:
                    price_change_value = current_price.price - prev_price

                changes.append(PriceChange(
                    product=product,
                    retailer_name=current_price.retailer.name,
                    current_price=current_price.price,
                    previous_price=prev_price,
                    price_change=price_change_value,
                    price_change_ratio=change_ratio,
                    status=status,
                    official_price=product.official_price
                ))

        return changes

    @staticmethod
    def find_lowest_prices(db: Session, model: Optional[str] = None) -> List[Dict]:
        """Find lowest price for each product (optionally filtered by model)"""
        query = db.query(Product)
        if model:
            query = query.filter(Product.model == model)

        products = query.all()
        results = []

        for product in products:
            # Get latest prices for this product
            latest_prices = (
                db.query(Price)
                .filter(Price.product_id == product.id)
                .order_by(Price.scraped_at.desc())
                .limit(10)  # Get recent prices from all retailers
                .all()
            )

            if not latest_prices:
                continue

            # Find lowest price
            lowest = min(latest_prices, key=lambda p: p.price if p.price else float('inf'))

            results.append({
                "product": product,
                "lowest_price": lowest.price,
                "retailer": lowest.retailer.name,
                "stock_status": lowest.stock_status,
                "product_url": lowest.product_url,
                "savings": product.official_price - lowest.price if lowest.price else 0,
                "discount_percentage": ((product.official_price - lowest.price) / product.official_price * 100)
                    if lowest.price else 0
            })

        return results


class ScraperService:
    """Service for managing web scraping operations"""

    def __init__(self, db: Session):
        self.db = db
        self.scrapers = {
            "MOMO": MOMOScraper(),
            "PChome": PChomeScraper(),
            "Coupang": CoupangScraper(),
            "SOGI": SOGIScraper()
        }

    async def scrape_all_products(
        self,
        product_ids: Optional[List[int]] = None,
        retailer_names: Optional[List[str]] = None
    ) -> Dict:
        """
        Scrape prices for products from all retailers.

        Args:
            product_ids: List of product IDs to scrape (None = all products)
            retailer_names: List of retailer names to scrape (None = all retailers)

        Returns:
            Dictionary with scraping results
        """
        # Get products to scrape
        query = self.db.query(Product)
        if product_ids:
            query = query.filter(Product.id.in_(product_ids))
        products = query.all()

        # Get retailers to scrape
        retailer_query = self.db.query(Retailer).filter(Retailer.active == True)
        if retailer_names:
            retailer_query = retailer_query.filter(Retailer.name.in_(retailer_names))
        retailers = retailer_query.all()

        products_scraped = 0
        retailers_scraped = 0
        prices_collected = 0
        errors = []

        # Scrape each product from each retailer
        for product in products:
            logger.info(f"Scraping product: {product.model} {product.capacity}")

            for retailer in retailers:
                scraper = self.scrapers.get(retailer.name)
                if not scraper:
                    logger.warning(f"No scraper found for {retailer.name}")
                    continue

                try:
                    # Initialize browser for scraper
                    await scraper.init_browser()

                    # Scrape product
                    result = await scraper.scrape_product(product.model, product.capacity)

                    # Save to database if price was found
                    if result.get("price"):
                        # Validate price
                        if validate_price(result["price"], product.official_price):
                            price_record = Price(
                                product_id=product.id,
                                retailer_id=retailer.id,
                                price=result["price"],
                                stock_status=result.get("stock_status", "缺貨"),
                                product_url=result.get("product_url"),
                                has_coupon=result.get("has_coupon", False),
                                cashback_note=result.get("cashback_note"),
                                includes_accessories=result.get("includes_accessories", False)
                            )
                            self.db.add(price_record)
                            prices_collected += 1
                        else:
                            errors.append(f"Invalid price for {product.model} from {retailer.name}: {result['price']}")
                    else:
                        logger.warning(f"No price found for {product.model} {product.capacity} on {retailer.name}")

                    # Close browser
                    await scraper.close_browser()

                except Exception as e:
                    error_msg = f"Error scraping {product.model} from {retailer.name}: {str(e)}"
                    logger.error(error_msg)
                    errors.append(error_msg)

                    # Ensure browser is closed even on error
                    try:
                        await scraper.close_browser()
                    except:
                        pass

            products_scraped += 1

        # Commit all changes
        try:
            self.db.commit()
            retailers_scraped = len(retailers)
        except Exception as e:
            self.db.rollback()
            error_msg = f"Database error: {str(e)}"
            logger.error(error_msg)
            errors.append(error_msg)

        return {
            "success": len(errors) == 0,
            "message": "Scraping completed" if len(errors) == 0 else f"Scraping completed with {len(errors)} errors",
            "products_scraped": products_scraped,
            "retailers_scraped": retailers_scraped,
            "prices_collected": prices_collected,
            "errors": errors
        }
