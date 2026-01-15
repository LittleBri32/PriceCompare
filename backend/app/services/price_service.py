from typing import List, Dict, Optional, Tuple
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, and_
from loguru import logger

from ..models import Product, Retailer, Price
from ..schemas import ProductPriceComparison, RetailerPrice, PriceChange
from ..scrapers.momo import MOMOScraper
from ..scrapers.pchome import PChomeScraper
from ..scrapers.coupang import CoupangScraper
from ..scrapers.sogi import SOGIScraper
from ..utils.helpers import validate_price, is_dealer_listing


class PriceService:
    """Service for price comparison and analysis"""

    def get_price_changes(self, db: Session, target_date: date) -> List[PriceChange]:
        """
        Compare prices between target_date and the previous day.
        """
        previous_date = target_date - timedelta(days=1)

        def get_prices_on_date(on_date: date) -> Dict[Tuple[int, int], Price]:
            start_datetime = datetime.combine(on_date, datetime.min.time())
            end_datetime = datetime.combine(on_date, datetime.max.time())

            latest_prices_subquery = db.query(
                Price.product_id,
                Price.retailer_id,
                func.max(Price.scraped_at).label('max_scraped_at')
            ).filter(
                Price.scraped_at.between(start_datetime, end_datetime)
            ).group_by(Price.product_id, Price.retailer_id).subquery()

            prices = db.query(Price).join(
                latest_prices_subquery,
                and_(
                    Price.product_id == latest_prices_subquery.c.product_id,
                    Price.retailer_id == latest_prices_subquery.c.retailer_id,
                    Price.scraped_at == latest_prices_subquery.c.max_scraped_at
                )
            ).options(
                joinedload(Price.product),
                joinedload(Price.retailer)
            ).all()

            return {(p.product_id, p.retailer_id): p for p in prices}

        today_prices = get_prices_on_date(target_date)
        yesterday_prices = get_prices_on_date(previous_date)

        all_keys = set(today_prices.keys()) | set(yesterday_prices.keys())
        changes = []

        for product_id, retailer_id in all_keys:
            today_price = today_prices.get((product_id, retailer_id))
            yesterday_price = yesterday_prices.get((product_id, retailer_id))

            p, r = None, None
            if today_price:
                p, r = today_price.product, today_price.retailer
            elif yesterday_price:
                p, r = yesterday_price.product, yesterday_price.retailer
            
            if not p or not r:
                continue

            change = PriceChange(
                product_id=p.id,
                product_model=f"{p.model} ({p.capacity})",
                retailer_id=r.id,
                retailer_name=r.name,
                previous_price=yesterday_price.price if yesterday_price else None,
                current_price=today_price.price if today_price else None,
                price_change=None,
                status=""
            )

            if today_price and yesterday_price:
                if today_price.price != yesterday_price.price:
                    change.price_change = today_price.price - yesterday_price.price
                    change.status = "上升" if change.price_change > 0 else "下降"
                else:
                    change.status = "價平"
            elif today_price:
                change.status = "新上架"
            else:
                change.status = "已下架"

            changes.append(change)

        return changes

    def find_lowest_prices(self, db: Session, model: Optional[str] = None) -> List[Dict]:
        """Find the lowest price for each product."""
        
        latest_prices_subquery = db.query(
            Price.product_id,
            Price.retailer_id,
            func.max(Price.scraped_at).label("max_scraped_at")
        ).group_by(Price.product_id, Price.retailer_id).subquery()

        query = db.query(
            Product.id.label("product_id"),
            Product.model,
            Product.capacity,
            Product.official_price,
            Retailer.name.label("retailer_name"),
            Price.price,
            Price.product_url
        ).join(
            latest_prices_subquery,
            and_(
                Price.product_id == latest_prices_subquery.c.product_id,
                Price.retailer_id == latest_prices_subquery.c.retailer_id,
                Price.scraped_at == latest_prices_subquery.c.max_scraped_at
            )
        ).join(Product, Price.product_id == Product.id).join(Retailer, Price.retailer_id == Retailer.id)
        
        if model:
            query = query.filter(Product.model.ilike(f"%{model}%"))

        all_prices = query.all()

        lowest_prices = {}
        for p in all_prices:
            key = (p.product_id, p.model, p.capacity)
            if key not in lowest_prices or p.price < lowest_prices[key]['price']:
                lowest_prices[key] = {
                    "product_id": p.product_id,
                    "model": p.model,
                    "capacity": p.capacity,
                    "official_price": p.official_price,
                    "retailer_name": p.retailer_name,
                    "price": p.price,
                    "product_url": p.product_url,
                    "savings": p.official_price - p.price if p.price and p.official_price else 0,
                    "discount_percentage": (1 - p.price / p.official_price) * 100 if p.price and p.official_price else 0,
                }
        
        return list(lowest_prices.values())

    @staticmethod
    def get_latest_prices(db: Session) -> List[ProductPriceComparison]:
        """Get latest prices for all products across all retailers, optimized version."""
        from sqlalchemy.orm import joinedload

        # 1. Find the latest scraped_at timestamp for each (product, retailer) pair
        latest_scrape_subquery = db.query(
            Price.product_id,
            Price.retailer_id,
            func.max(Price.scraped_at).label('max_scraped_at')
        ).group_by(
            Price.product_id,
            Price.retailer_id
        ).subquery()

        # 2. Join to get the full price records for these latest timestamps
        latest_prices_query = db.query(Price).join(
            latest_scrape_subquery,
            and_(
                Price.product_id == latest_scrape_subquery.c.product_id,
                Price.retailer_id == latest_scrape_subquery.c.retailer_id,
                Price.scraped_at == latest_scrape_subquery.c.max_scraped_at
            )
        ).options(
            joinedload(Price.retailer),
            joinedload(Price.product)
        ).all()

        # 3. Group prices by product
        product_prices_map: Dict[int, List[RetailerPrice]] = {}
        for price in latest_prices_query:
            if price.product_id not in product_prices_map:
                product_prices_map[price.product_id] = []

            product_prices_map[price.product_id].append(
                RetailerPrice(
                    retailer_name=price.retailer.name,
                    price=price.price,
                    stock_status=price.stock_status,
                    product_url=price.product_url,
                    has_coupon=price.has_coupon,
                    cashback_note=price.cashback_note,
                    includes_accessories=price.includes_accessories,
                    scraped_at=price.scraped_at,
                )
            )

        # 4. Build the final response
        all_products = db.query(Product).all()
        results = []
        for product in all_products:
            retailer_prices = product_prices_map.get(product.id, [])
            lowest_price = None
            lowest_retailer = None

            if retailer_prices:
                valid_prices = [p for p in retailer_prices if p.price is not None]
                if valid_prices:
                    min_price_obj = min(valid_prices, key=lambda x: x.price)
                    lowest_price = min_price_obj.price
                    lowest_retailer = min_price_obj.retailer_name

            results.append(ProductPriceComparison(
                product=product,
                prices=retailer_prices,
                lowest_price=lowest_price,
                lowest_retailer=lowest_retailer
            ))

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
        """
        logger.info("Starting scrape_all_products task.")
        
        # Get products to scrape
        query = self.db.query(Product)
        if product_ids:
            query = query.filter(Product.id.in_(product_ids))
        products = query.all()
        logger.info(f"Found {len(products)} products to scrape.")

        # Get retailers to scrape
        retailer_query = self.db.query(Retailer).filter(Retailer.active == True)
        if retailer_names:
            retailer_query = retailer_query.filter(Retailer.name.in_(retailer_names))
        retailers = retailer_query.all()
        logger.info(f"Found {len(retailers)} active retailers to scrape.")

        products_scraped = 0
        prices_collected = 0
        errors = []

        if not products or not retailers:
            logger.warning("No products or retailers to scrape. Exiting.")
            return {
                "success": True,
                "message": "No products or retailers configured for scraping.",
                "products_scraped": 0,
                "retailers_scraped": 0,
                "prices_collected": 0,
                "errors": []
            }

        # Scrape each product from each retailer
        for product in products:
            logger.info(f"Scraping product: {product.model} {product.capacity}")

            for retailer in retailers:
                scraper = self.scrapers.get(retailer.name)
                if not scraper:
                    logger.warning(f"No scraper found for {retailer.name}")
                    continue

                logger.debug(f"Scraping {product.model} from {retailer.name}...")
                try:
                    await scraper.init_browser()
                    result = await scraper.scrape_product_with_aliases(product.model, product.capacity)
                    logger.debug(f"Scrape result for {product.model} from {retailer.name}: {result}")

                    if result and result.get("price"):
                        if is_dealer_listing(result["price"], product.official_price):
                            logger.warning(f"Skipping dealer listing for {product.model} from {retailer.name}: {result['price']}")
                            continue
                        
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
                            logger.info(f"Successfully collected price for {product.model} from {retailer.name}: {result['price']}")
                        else:
                            error_msg = f"Invalid price for {product.model} from {retailer.name}: {result['price']}"
                            logger.error(error_msg)
                            errors.append(error_msg)
                    else:
                        logger.warning(f"No price found for {product.model} {product.capacity} on {retailer.name}")

                except Exception as e:
                    error_msg = f"Error scraping {product.model} from {retailer.name}: {str(e)}"
                    logger.error(error_msg, exc_info=True)
                    errors.append(error_msg)
                finally:
                    if scraper.browser:
                        await scraper.close_browser()

            products_scraped += 1

        try:
            self.db.commit()
            logger.info(f"Committed {prices_collected} new price records to the database.")
        except Exception as e:
            self.db.rollback()
            error_msg = f"Database commit error: {str(e)}"
            logger.error(error_msg, exc_info=True)
            errors.append(error_msg)

        logger.info(f"Scraping task finished. Products scraped: {products_scraped}, Prices collected: {prices_collected}, Errors: {len(errors)}")

        return {
            "success": len(errors) == 0,
            "message": "Scraping completed" if not errors else f"Scraping completed with {len(errors)} errors.",
            "products_scraped": products_scraped,
            "retailers_scraped": len(retailers),
            "prices_collected": prices_collected,
            "errors": errors
        }
