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
        search_query = f"{model} {converted_capacity}"
        encoded_query = quote(search_query)
        
        # 參數說明 (參考文章):
        # q: 關鍵字
        # page: 頁數
        # sort: sale/dc (有貨優先)
        return f"{self.search_api}?q={encoded_query}&page=1&sort=sale/dc"

    async def scrape_product(self, model: str, capacity: str) -> Dict:
        """
        Scrape PChome for product information using API.
        """
        try:
            search_url = self.build_search_url(model, capacity)
            logger.info(f"Searching PChome API: {search_url}")

            # --- 修改點 2: 抓取 API 資料 ---
            # 因為是 API，回傳的是純文字 (JSON)，不需要等待特定的 HTML 元素
            # wait_for="body" 確保請求完成即可
            response_text = await self.fetch_page(search_url, wait_for="body", timeout=30000)
            
            # 有些瀏覽器直接打開 JSON 會加上 <pre> 標籤，這裡做個簡單清理
            if "<pre" in response_text:
                soup = BeautifulSoup(response_text, 'lxml')
                response_text = soup.get_text()

            # --- 修改點 3: 解析 JSON ---
            try:
                data = json.loads(response_text)
            except json.JSONDecodeError:
                logger.error("Failed to parse PChome API response as JSON")
                return self._create_empty_result()

            # 檢查是否有商品 (totalRows > 0 且 prods 不為空)
            if data.get('totalRows', 0) == 0 or not data.get('prods'):
                logger.warning(f"No products found for {model} {capacity} on PChome API")
                return self._create_empty_result(status="缺貨")

            products = data.get('prods', [])
            
            target_product = None
            final_price = None
            final_url = None

            # --- 修改點 4: 遍歷 JSON 資料 ---
            # API 回傳的欄位參考文章: Id, name, price, describe
            for item in products[:15]:  # Check more products
                title_text = item.get('name', '')

                # 精確模型匹配（避免 iPhone 17 匹配到 iPhone 17 Pro）
                if not validate_model_match(title_text, model):
                    logger.debug(f"PChome: Model mismatch - title '{title_text}' vs model '{model}'")
                    continue

                # 容量匹配
                if not validate_capacity_match(title_text, capacity):
                    logger.debug(f"PChome: Capacity mismatch - title '{title_text}' vs capacity '{capacity}'")
                    continue

                # 排除配件
                if is_accessory_product(title_text, model):
                    logger.debug(f"PChome: Accessory detected - '{title_text}'")
                    continue

                # 排除福利品
                if is_refurbished_product(title_text):
                    continue

                # 取得價格
                price = item.get('price')

                # 價格過濾
                if price and price > 100000:
                    continue

                # 找到目標
                target_product = item
                final_price = price

                # 組合商品網址: https://24h.pchome.com.tw/prod/{Id}
                prod_id = item.get('Id')
                if prod_id:
                    final_url = f"https://24h.pchome.com.tw/prod/{prod_id}"

                break

            if not target_product:
                return self._create_empty_result(status="缺貨")

            # --- 修改點 5: 確認庫存 ---
            # API 中的 'ButtonType' 或 'qty' 可以判斷庫存，但搜尋 API 可能沒有即時庫存
            # 文章提到可以使用 button API 確認，但為了簡化，我們先假設搜尋結果有顯示就是有貨
            # 或者檢查 API 回傳的 qty (如果有的話)
            stock_status = "現貨"
            
            # 如果 API 裡的 qty 為 0，則標記缺貨
            if target_product.get('qty', 0) <= 0:
                 # 有些 API 結構 qty 代表庫存數，有些是 button type
                 stock_status = "缺貨" 

            # 為了保險起見，我們還是進內頁確認一次，順便偵測配件
            # 這一步如果不做，速度會極快，但可能會買到缺貨商品
            includes_accessories = False
            if final_url:
                try:
                    # 快速抓取內頁 HTML 偵測配件與按鈕
                    detail_html = await self.fetch_page(final_url, wait_for="body")
                    includes_accessories = detect_accessories(detail_html)
                    
                    # 再次確認內頁按鈕狀態
                    detail_soup = BeautifulSoup(detail_html, 'lxml')
                    buttons = detail_soup.select('button, .o-btn, li.add_cart')
                    for btn in buttons:
                        btn_text = btn.get_text(strip=True)
                        if "貨到通知" in btn_text or "售完" in btn_text:
                            stock_status = "缺貨"
                            break
                except Exception as e:
                    logger.warning(f"Failed to fetch detail page, assuming in stock: {e}")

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