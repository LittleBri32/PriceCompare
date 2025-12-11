from typing import Dict
from bs4 import BeautifulSoup
from loguru import logger
from .base import BaseScraper
from ..utils.helpers import extract_cashback, detect_accessories


class CoupangScraper(BaseScraper):
    """Scraper for Coupang shopping site"""

    def __init__(self):
        super().__init__("Coupang")
        self.base_url = "https://www.coupang.com.tw"

    def build_search_url(self, model: str, capacity: str) -> str:
        """Build Coupang search URL"""
        from urllib.parse import quote
        search_query = f"{model} {capacity}"
        encoded_query = quote(search_query)
        return f"{self.base_url}/search?q={encoded_query}"

    async def scrape_product(self, model: str, capacity: str) -> Dict:
        """
        Scrape Coupang for product information.
        Special feature: Extracts cashback (酷澎幣) information
        """
        try:
            search_url = self.build_search_url(model, capacity)
            html_content = await self.fetch_page(search_url)

            soup = BeautifulSoup(html_content, 'lxml')

            # Find product listings
            # Note: These selectors need to be updated based on actual Coupang HTML structure
            product_items = soup.select('.search-product, .product-item')

            if not product_items:
                logger.warning(f"No products found for {model} {capacity} on Coupang")
                return self._create_empty_result()

            # Get first product
            first_product = product_items[0]

            # Extract price
            price_elem = first_product.select_one('.price, .sale-price, .product-price')
            price_str = price_elem.get_text(strip=True) if price_elem else None
            price = self.parse_price(price_str)

            # Extract product URL
            link_elem = first_product.select_one('a')
            product_url = link_elem.get('href') if link_elem else None
            if product_url and not product_url.startswith('http'):
                product_url = self.base_url + product_url

            # Get product details page
            product_html = ""
            if product_url:
                try:
                    product_html = await self.fetch_page(product_url)
                except Exception as e:
                    logger.error(f"Error fetching product page: {e}")

            # Detect stock status
            full_text = html_content + product_html
            stock_status = self.detect_stock_status(full_text)

            # Extract cashback information (Coupang specific)
            cashback_note = extract_cashback(full_text)

            # Detect accessories
            includes_accessories = detect_accessories(full_text)

            result = {
                "price": price,
                "stock_status": stock_status,
                "product_url": product_url,
                "has_coupon": False,  # Coupang doesn't have coupon system
                "cashback_note": cashback_note,  # Coupang specific
                "includes_accessories": includes_accessories
            }

            logger.info(f"Coupang scraping result for {model} {capacity}: {result}")
            return result

        except Exception as e:
            logger.error(f"Error scraping Coupang for {model} {capacity}: {e}")
            return self._create_empty_result()

    def _create_empty_result(self) -> Dict:
        """Create empty result for failed scraping"""
        return {
            "price": None,
            "stock_status": "缺貨",
            "product_url": None,
            "has_coupon": False,
            "cashback_note": None,
            "includes_accessories": False
        }
