import json
import asyncio
from typing import Dict, Optional
from bs4 import BeautifulSoup
from loguru import logger
from .base import BaseScraper
from ..utils.helpers import (
    detect_accessories,
    convert_capacity_format,
    is_refurbished_product,
    validate_model_match,
    validate_capacity_match,
    is_accessory_product
)

class PChomeScraper(BaseScraper):
    """Scraper for PChome shopping site using Internal API"""

    def __init__(self):
        super().__init__("PChome")
        self.base_url = "https://24h.pchome.com.tw"
        # --- 修改點 1: 改用 API URL ---
        # 參考文章中的 API 端點，這能直接取得 JSON 資料
        self.search_api = "https://ecshweb.pchome.com.tw/search/v3.3/all/results"

    def build_search_url(self, model: str, capacity: str) -> str:
        """
        Build PChome API search URL.
        """
        from urllib.parse import quote
        # PChome 習慣使用 256G 而非 256GB
        converted_capacity = convert_capacity_format(capacity, "PChome")
        # PChome 需要 "Apple" 前綴才能找到 AirPods 實際產品
        prefix = "Apple " if "airpods" in model.lower() else ""
        search_query = f"{prefix}{model} {converted_capacity}".strip()
        encoded_query = quote(search_query)
        
        # 參數說明 (參考文章):
        # q: 關鍵字
        # page: 頁數
        # sort: sale/dc (有貨優先)
        return f"{self.search_api}?q={encoded_query}&page=1&sort=sale/dc"

    async def scrape_product(self, model: str, capacity: str, official_price: int = 0) -> Dict:
        """
        Scrape PChome for product information using API.
        """
        try:
            search_url = self.build_search_url(model, capacity)
            logger.info(f"Searching PChome API: {search_url}")

            response_text = await self.fetch_page(search_url, wait_for="body", timeout=30000)

            if "<pre" in response_text:
                soup = BeautifulSoup(response_text, 'lxml')
                response_text = soup.get_text()

            try:
                data = json.loads(response_text)
            except json.JSONDecodeError:
                logger.error("Failed to parse PChome API response as JSON")
                return self._create_empty_result()

            if data.get('totalRows', 0) == 0 or not data.get('prods'):
                logger.warning(f"No products found for {model} {capacity} on PChome API")
                return self._create_empty_result(status="缺貨")

            products = data.get('prods', [])
            candidates = []

            for item in products[:20]:
                title_text = item.get('name', '')
                price = item.get('price')

                if not price or price <= 0:
                    continue

                if price < 1500 and "airpods" in model.lower():
                    logger.debug(f"PChome: Skipping suspicious low price '{price}' for '{title_text}'")
                    continue

                if not validate_model_match(title_text, model):
                    continue

                if not validate_capacity_match(title_text, capacity):
                    continue

                if is_refurbished_product(title_text):
                    continue

                if is_accessory_product(title_text, model, price=price, official_price=official_price):
                    continue

                # 官方售價上限：price > official_price 必定錯誤
                if official_price and price > official_price:
                    logger.debug(f"PChome: Price {price} > official {official_price}, skipping '{title_text}'")
                    continue

                prod_id = item.get('Id')
                url = f"https://24h.pchome.com.tw/prod/{prod_id}" if prod_id else None
                candidates.append({"item": item, "price": price, "url": url})

            if not candidates:
                return self._create_empty_result(status="缺貨")

            # 取最低價候選
            best = min(candidates, key=lambda x: x["price"])
            target_product = best["item"]
            final_price = best["price"]
            final_url = best["url"]
            logger.info(f"PChome: Picked cheapest from {len(candidates)} candidates: {final_price}")

            # Stock check logic - default to in-stock, verify with detail page
            stock_status = "現貨"

            includes_accessories = False
            if final_url:
                try:
                    detail_html = await self.fetch_page(final_url, wait_for="body")
                    includes_accessories = detect_accessories(detail_html)
                    
                    detail_soup = BeautifulSoup(detail_html, 'lxml')
                    # More specific button check to avoid false positives
                    buy_button = detail_soup.select_one('#ShoppingButton, .c-button--primary')
                    if buy_button and ("貨到通知" in buy_button.get_text() or "售完" in buy_button.get_text()):
                        stock_status = "缺貨"
                except Exception as e:
                    logger.warning(f"Failed to fetch detail page: {e}")

            result = {
                "price": final_price,
                "stock_status": stock_status,
                "product_url": final_url,
                "has_coupon": False,
                "cashback_note": None,
                "includes_accessories": includes_accessories
            }

            logger.info(f"PChome result: {result}")
            return result

        except Exception as e:
            logger.error(f"Error scraping PChome: {e}")
            return self._create_empty_result()

    def _create_empty_result(self, status="缺貨") -> Dict:
        return {
            "price": None,
            "stock_status": status,
            "product_url": None,
            "has_coupon": False,
            "cashback_note": None,
            "includes_accessories": False
        }