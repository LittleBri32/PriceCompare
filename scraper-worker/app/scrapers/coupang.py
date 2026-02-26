from typing import Dict, Optional
import re
from urllib.parse import quote, urljoin
from bs4 import BeautifulSoup
from loguru import logger
from .base import BaseScraper
from ..utils.helpers import (
    extract_cashback,
    detect_accessories,
    convert_capacity_format,
    is_refurbished_product,
    validate_model_match,
    validate_capacity_match,
    is_accessory_product
)

class CoupangScraper(BaseScraper):
    """Scraper for Coupang shopping site"""

    def __init__(self):
        super().__init__("Coupang")
        self.base_url = "https://tw.coupang.com"

    def build_search_url(self, model: str, capacity: str) -> str:
        """
        Build Coupang search URL.
        Coupang rule: 當搜不到產品，代表缺貨
        """
        converted_capacity = convert_capacity_format(capacity, "Coupang")
        prefix = "Apple " if "airpods" in model.lower() else ""
        search_query = f"{prefix}{model} {converted_capacity}".strip()
        encoded_query = quote(search_query)
        return f"{self.base_url}/np/search?component=&q={encoded_query}&channel=user"

    def _clean_price(self, price_str: str) -> Optional[int]:
        if not price_str: return None
        cleaned = re.sub(r'[^\d]', '', price_str)
        try:
            return int(cleaned)
        except ValueError:
            return None

    async def scrape_product(self, model: str, capacity: str, official_price: int = 0) -> Dict:
        """
        Scrape Coupang for product information.

        Coupang rules:
        1. 搜不到產品 = 缺貨
        2. 10幾萬代表缺貨
        """
        try:
            search_url = self.build_search_url(model, capacity)
            html_content = await self.fetch_page(search_url)
            soup = BeautifulSoup(html_content, 'lxml')

            product_items = soup.select('ul#productList > li, .search-product')

            if not product_items:
                logger.warning(f"No products found for {model} {capacity} on Coupang (Rule: Out of Stock)")
                return self._create_empty_result(status="缺貨")

            candidates = []

            for item in product_items[:10]:
                title_elem = item.select_one('.name')
                if not title_elem:
                    continue
                title_text = title_elem.get_text(strip=True)

                if not validate_model_match(title_text, model):
                    continue
                if not validate_capacity_match(title_text, capacity):
                    continue
                if is_refurbished_product(title_text):
                    continue

                price_elem = item.select_one('strong.price-value, .sales-price')
                price_str = price_elem.get_text(strip=True) if price_elem else None
                price = self._clean_price(price_str)

                if not price or price > 100000:
                    continue
                    
                if is_accessory_product(title_text, model, price=price, official_price=official_price):
                    continue

                # 官方售價上限
                if official_price and price > official_price:
                    logger.debug(f"Coupang: Price {price} > official {official_price}, skipping '{title_text}'")
                    continue

                link_elem = item.select_one('a')
                url = urljoin(self.base_url, link_elem.get('href')) if link_elem else None
                candidates.append({"elem": item, "price": price, "url": url})

            if not candidates:
                return self._create_empty_result(status="缺貨")

            # 取最低價候選
            best = min(candidates, key=lambda x: x["price"])
            target_product = best["elem"]
            price = best["price"]
            product_url = best["url"]
            logger.info(f"Coupang: Picked cheapest from {len(candidates)} candidates: {price}")

            # 庫存狀態
            stock_status = "現貨"
            if target_product.select_one('.out-of-stock'):
                stock_status = "缺貨"

            # 進入內頁
            product_html = ""
            cashback_note = None
            
            if product_url and stock_status != "缺貨":
                try:
                    product_html = await self.fetch_page(product_url)
                    detail_soup = BeautifulSoup(product_html, 'lxml')
                    
                    # 再次確認按鈕
                    buy_btn_text = detail_soup.select_one('.prod-buy-btn, .prod-cart-btn')
                    if buy_btn_text and "貨到通知" in buy_btn_text.get_text():
                        stock_status = "缺貨"
                    
                    # 酷澎幣
                    cash_elem = detail_soup.select_one('.cash-back-rating') 
                    if cash_elem:
                        cashback_note = cash_elem.get_text(strip=True)
                    else:
                        cashback_note = extract_cashback(detail_soup.get_text())

                except Exception as e:
                    logger.error(f"Error fetching Coupang detail: {e}")

            includes_accessories = detect_accessories(html_content + product_html)

            result = {
                "price": price,
                "stock_status": stock_status,
                "product_url": product_url,
                "has_coupon": False,
                "cashback_note": cashback_note,
                "includes_accessories": includes_accessories
            }
            return result

        except Exception as e:
            logger.error(f"Error scraping Coupang: {e}")
            return self._create_empty_result()

    def _create_empty_result(self, status="未知") -> Dict:
        return {
            "price": None,
            "stock_status": status,
            "product_url": None,
            "has_coupon": False,
            "cashback_note": None,
            "includes_accessories": False
        }