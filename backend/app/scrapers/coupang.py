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
    is_refurbished_product
)


class CoupangScraper(BaseScraper):
    """Scraper for Coupang shopping site"""

    def __init__(self):
        super().__init__("Coupang")
        self.base_url = "https://www.coupang.com.tw"

    def build_search_url(self, model: str, capacity: str) -> str:
        """
        Build Coupang search URL.

        Coupang rules:
        - Uses "256GB" format (standard format)
        - 當搜不到產品，代表缺貨
        """
        # Coupang 使用標準的 GB/TB 格式
        converted_capacity = convert_capacity_format(capacity, "Coupang")

        # Coupang 的搜尋路徑通常是 /np/search
        # channel=user 是模擬使用者行為的常見參數
        search_query = f"{model} {converted_capacity}"
        encoded_query = quote(search_query)
        return f"{self.base_url}/np/search?component=&q={encoded_query}&channel=user"

    def _clean_price(self, price_str: str) -> Optional[int]:
        """移除價格中的非數字字符（如 $ 或 ,）"""
        if not price_str:
            return None
        cleaned = re.sub(r'[^\d]', '', price_str)
        try:
            return int(cleaned)
        except ValueError:
            return None

    async def scrape_product(self, model: str, capacity: str) -> Dict:
        """
        Scrape Coupang for product information.
        """
        try:
            search_url = self.build_search_url(model, capacity)
            logger.info(f"Searching Coupang: {search_url}")

            html_content = await self.fetch_page(search_url)
            soup = BeautifulSoup(html_content, 'lxml')

            # Coupang 搜尋結果列表通常在 id="productList" 內的 li
            product_items = soup.select('ul#productList > li')

            if not product_items:
                # 備用選擇器，防止改版
                product_items = soup.select('.search-product')

            if not product_items:
                logger.warning(f"No products found for {model} {capacity} on Coupang")
                return self._create_empty_result()

            target_product = None

            # 標題過濾邏輯：Coupang 很容易搜到周邊配件，必須檢查標題
            for item in product_items[:5]:  # 檢查前 5 個結果
                title_elem = item.select_one('.name')
                if not title_elem:
                    continue

                title_text = title_elem.get_text(strip=True)

                # 1. 確認標題包含型號
                if model.lower() not in title_text.lower():
                    continue

                # 2. 排除福利品/二手機 (Coupang 也有翻新機)
                if is_refurbished_product(title_text):
                    logger.info(f"Skipping refurbished product: {title_text}")
                    continue

                # 找到符合的產品
                target_product = item
                break

            # 如果找不到符合的產品，可能都是配件或福利品
            if not target_product and product_items:
                logger.warning(f"No suitable products found for {model} {capacity} on Coupang")
                return self._create_empty_result()

            # 1. 提取價格
            # Coupang 價格通常在 strong.price-value
            price_elem = target_product.select_one('strong.price-value, .sales-price')
            price_str = price_elem.get_text(strip=True) if price_elem else None
            price = self._clean_price(price_str)

            # 2. 提取商品連結
            link_elem = target_product.select_one('a')
            product_rel_url = link_elem.get('href') if link_elem else None
            product_url = None
            if product_rel_url:
                product_url = urljoin(self.base_url, product_rel_url)

            # 3. 偵測庫存狀態 (初步)
            # Coupang 列表頁若缺貨，會有一個 overlay 遮罩
            stock_status = "現貨"
            out_of_stock_mask = target_product.select_one('.out-of-stock')
            if out_of_stock_mask:
                stock_status = "缺貨"

            # 4. 進入商品詳情頁 (為了抓取酷澎幣與更準確的庫存)
            product_html = ""
            cashback_note = None
            
            if product_url and stock_status != "缺貨":
                try:
                    product_html = await self.fetch_page(product_url)
                    detail_soup = BeautifulSoup(product_html, 'lxml')
                    
                    # 二次確認庫存 (詳情頁的按鈕狀態)
                    # Coupang 缺貨時按鈕通常會變成 "貨到通知我"
                    buy_btn_text = detail_soup.select_one('.prod-buy-btn, .prod-cart-btn')
                    if buy_btn_text and "貨到通知" in buy_btn_text.get_text():
                        stock_status = "缺貨"
                    
                    # 抓取酷澎幣 (Coupang Cash)
                    # 通常顯示為 "最高回饋 xxx 酷澎幣"
                    cash_elem = detail_soup.select_one('.cash-back-rating') 
                    if cash_elem:
                        cashback_note = cash_elem.get_text(strip=True)
                    else:
                        # 嘗試使用 helper 從全文提取
                        cashback_note = extract_cashback(detail_soup.get_text())

                except Exception as e:
                    logger.error(f"Error fetching product detail page: {e}")

            # 5. 偵測配件
            full_text_combined = html_content + product_html
            includes_accessories = detect_accessories(full_text_combined)

            result = {
                "price": price,
                "stock_status": stock_status,
                "product_url": product_url,
                "has_coupon": False, # Coupang 主要是直接降價或酷澎幣，較少領券模式
                "cashback_note": cashback_note,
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
            "stock_status": "未知",
            "product_url": None,
            "has_coupon": False,
            "cashback_note": None,
            "includes_accessories": False
        }