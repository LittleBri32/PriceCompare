from typing import Dict
from bs4 import BeautifulSoup
from loguru import logger
from .base import BaseScraper
from ..utils.helpers import (
    detect_accessories,
    convert_capacity_format,
    is_refurbished_product
)


class PChomeScraper(BaseScraper):
    """Scraper for PChome shopping site"""

    def __init__(self):
        super().__init__("PChome")
        self.base_url = "https://24h.pchome.com.tw"
        self.search_base = "https://24h.pchome.com.tw/search/v4/web"

    def build_search_url(self, model: str, capacity: str) -> str:
        """
        Build PChome search URL.

        Important: PChome requires "256G" format, not "256GB"
        """
        from urllib.parse import quote

        # Convert capacity format for PChome (256GB -> 256G)
        converted_capacity = convert_capacity_format(capacity, "PChome")

        search_query = f"{model} {converted_capacity}"
        encoded_query = quote(search_query)
        return f"{self.search_base}?q={encoded_query}"

    async def scrape_product(self, model: str, capacity: str) -> Dict:
        """
        Scrape PChome for product information.

        PChome rules:
        - 看是否可下拉選購來判斷庫存
        - 排除福利品
        """
        try:
            search_url = self.build_search_url(model, capacity)
            html_content = await self.fetch_page(search_url)

            soup = BeautifulSoup(html_content, 'lxml')

            # Find product listings
            # Note: These selectors need to be updated based on actual PChome HTML structure
            product_items = soup.select('.prod_list .item, .c-prodInfo')

            if not product_items:
                logger.warning(f"No products found for {model} {capacity} on PChome")
                return self._create_empty_result()

            # 尋找第一個非福利品的產品
            first_product = None
            for item in product_items[:5]:
                # 檢查標題
                title_elem = item.select_one('.name, .prod_name, h5')
                if not title_elem:
                    continue

                title_text = title_elem.get_text(strip=True)

                # 排除福利品
                if is_refurbished_product(title_text):
                    logger.info(f"Skipping refurbished product: {title_text}")
                    continue

                # 找到符合的產品
                first_product = item
                break

            # 如果都是福利品，就返回空結果
            if not first_product:
                logger.warning(f"All products are refurbished for {model} {capacity} on PChome")
                return self._create_empty_result()

            # Extract price
            price_elem = first_product.select_one('.price, .value')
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

            # Detect stock status (特別注意現貨/預購)
            full_text = html_content + product_html
            stock_status = self.detect_stock_status(full_text)

            # Detect accessories
            includes_accessories = detect_accessories(full_text)

            result = {
                "price": price,
                "stock_status": stock_status,
                "product_url": product_url,
                "has_coupon": False,  # PChome doesn't have coupon system like MOMO
                "cashback_note": None,
                "includes_accessories": includes_accessories
            }

            logger.info(f"PChome scraping result for {model} {capacity}: {result}")
            return result

        except Exception as e:
            logger.error(f"Error scraping PChome for {model} {capacity}: {e}")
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
