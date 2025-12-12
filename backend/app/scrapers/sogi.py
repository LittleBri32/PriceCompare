from typing import Dict
from bs4 import BeautifulSoup
from loguru import logger
from .base import BaseScraper
from ..utils.helpers import (
    detect_accessories,
    convert_capacity_format,
    is_refurbished_product
)


class SOGIScraper(BaseScraper):
    """Scraper for SOGI shopping site"""

    def __init__(self):
        super().__init__("SOGI")
        self.base_url = "https://www.sogi.com.tw"

    def build_search_url(self, model: str, capacity: str) -> str:
        """
        Build SOGI search URL.

        SOGI rule: Use Google search with "型號 + 手機王" format
        Example: Google "iPhone 17 256GB 手機王"
        """
        from urllib.parse import quote

        # SOGI 使用標準的 GB/TB 格式
        converted_capacity = convert_capacity_format(capacity, "SOGI")

        # Use Google search: "型號 容量 手機王"
        search_query = f"{model} {converted_capacity} 手機王"
        encoded_query = quote(search_query)

        # Google search URL
        return f"https://www.google.com/search?q={encoded_query}"

    async def scrape_product(self, model: str, capacity: str) -> Dict:
        """
        Scrape SOGI for product information.

        SOGI uses Google search to find product pages on sogi.com.tw (手機王)
        """
        try:
            # Step 1: Google search for "model capacity 手機王"
            search_url = self.build_search_url(model, capacity)
            logger.info(f"Searching via Google: {search_url}")

            html_content = await self.fetch_page(search_url)
            soup = BeautifulSoup(html_content, 'lxml')

            # Step 2: Find SOGI links from Google search results
            # Google search results are in <div class="g"> or <div class="tF2Cxc">
            search_results = soup.select('.g a, .tF2Cxc a, #search a')

            sogi_link = None
            for link_elem in search_results:
                href = link_elem.get('href', '')
                # Find first sogi.com.tw link
                if 'sogi.com.tw' in href and '/products/' in href:
                    # Clean up Google redirect URL if present
                    if href.startswith('/url?q='):
                        # Extract actual URL from Google redirect
                        import re
                        match = re.search(r'/url\?q=([^&]+)', href)
                        if match:
                            from urllib.parse import unquote
                            sogi_link = unquote(match.group(1))
                    else:
                        sogi_link = href
                    break

            if not sogi_link:
                logger.warning(f"No SOGI product link found for {model} {capacity}")
                return self._create_empty_result()

            product_url = sogi_link
            logger.info(f"Found SOGI product URL: {product_url}")

            # Step 3: Fetch the SOGI product page
            try:
                product_html = await self.fetch_page(product_url)
                detail_soup = BeautifulSoup(product_html, 'lxml')
            except Exception as e:
                logger.error(f"Error fetching SOGI product page: {e}")
                return self._create_empty_result()

            # Step 4: Extract price from SOGI product page
            # Note: These selectors need to be updated based on actual SOGI HTML structure
            price_elem = detail_soup.select_one('.price, .product-price, .price-value')
            price_str = price_elem.get_text(strip=True) if price_elem else None
            price = self.parse_price(price_str)

            # Step 5: Check for refurbished products
            page_text = detail_soup.get_text()
            title_elem = detail_soup.select_one('h1, .product-title, .title')
            title_text = title_elem.get_text(strip=True) if title_elem else ""

            if is_refurbished_product(title_text):
                logger.info(f"SOGI product is refurbished: {title_text}")
                return self._create_empty_result()

            # Step 6: Detect stock status
            stock_status = self.detect_stock_status(page_text)

            # Step 7: Detect accessories
            includes_accessories = detect_accessories(page_text)

            result = {
                "price": price,
                "stock_status": stock_status,
                "product_url": product_url,  # 永遠返回 URL
                "has_coupon": False,  # SOGI doesn't have coupon system
                "cashback_note": None,
                "includes_accessories": includes_accessories
            }

            logger.info(f"SOGI scraping result for {model} {capacity}: {result}")
            return result

        except Exception as e:
            logger.error(f"Error scraping SOGI for {model} {capacity}: {e}")
            import traceback
            traceback.print_exc()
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
