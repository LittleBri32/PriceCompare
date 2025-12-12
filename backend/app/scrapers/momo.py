from typing import Dict, Optional
import re
from bs4 import BeautifulSoup
from loguru import logger
from urllib.parse import quote, urljoin
from .base import BaseScraper
from ..utils.helpers import detect_coupon, detect_accessories

class MOMOScraper(BaseScraper):
    """Scraper for MOMO shopping site"""

    def __init__(self):
        super().__init__("MOMO")
        self.base_url = "https://www.momoshop.com.tw"

    def build_search_url(self, model: str, capacity: str) -> str:
        """Build MOMO search URL"""
        # 組合關鍵字，例如 "iPhone 17 512GB"
        search_query = f"{model} {capacity}"
        encoded_query = quote(search_query)
        # searchType=1 代表以相關度排序，確保最符合的商品在前面
        return f"{self.base_url}/search/searchShop.jsp?keyword={encoded_query}&searchType=1"

    def _clean_price(self, price_str: str) -> Optional[int]:
        """移除價格中的非數字字符（如 $ 或 ,）"""
        if not price_str:
            return None
        # 只保留數字
        cleaned = re.sub(r'[^\d]', '', price_str)
        try:
            return int(cleaned)
        except ValueError:
            return None

    async def scrape_product(self, model: str, capacity: str) -> Dict:
        """
        Scrape MOMO for product information.
        """
        try:
            search_url = self.build_search_url(model, capacity)
            logger.info(f"Searching MOMO: {search_url}")
            
            html_content = await self.fetch_page(search_url)
            soup = BeautifulSoup(html_content, 'lxml')

            # MOMO 搜尋結果列表選擇器
            # 通常在 .listArea ul > li 裡面
            product_items = soup.select('.listArea ul > li')

            if not product_items:
                # 備用選擇器，有時 MOMO 改版會變
                product_items = soup.select('.searchPrdList > li')

            if not product_items:
                logger.warning(f"No products found for {model} {capacity} on MOMO")
                return self._create_empty_result()

            target_product = None
            
            # 遍歷前幾個結果，尋找標題最符合的（避免抓到手機殼）
            for item in product_items[:3]:
                title_elem = item.select_one('.prdName')
                if not title_elem:
                    continue
                
                title_text = title_elem.get_text(strip=True)
                
                # 簡單過濾：如果標題不包含型號，可能不是我們要的
                # 注意：這裡假設 model 是 "iPhone 17" 這種核心關鍵字
                if model.lower() in title_text.lower():
                    target_product = item
                    break
            
            # 如果找不到符合的，就拿第一個
            if not target_product:
                target_product = product_items[0]

            # 1. 提取價格
            price_elem = target_product.select_one('.price b, .money .price')
            price_str = price_elem.get_text(strip=True) if price_elem else None
            price = self._clean_price(price_str)

            # 2. 提取商品連結
            link_elem = target_product.select_one('a.goodsUrl')
            product_rel_url = link_elem.get('href') if link_elem else None
            product_url = None
            
            if product_rel_url:
                if not product_rel_url.startswith('http'):
                    product_url = urljoin(self.base_url, product_rel_url)
                else:
                    product_url = product_rel_url

            # 3. 進入商品詳情頁抓取更多資訊 (庫存、折價券)
            product_html = ""
            stock_status = "現貨" # 預設
            
            if product_url:
                try:
                    product_html = await self.fetch_page(product_url)
                    detail_soup = BeautifulSoup(product_html, 'lxml')
                    
                    # 偵測缺貨狀態
                    # MOMO 缺貨時通常會有圖片顯示 "售完" 或按鈕變灰
                    buy_button = detail_soup.select_one('#buy_yes img') # 立即購買按鈕圖片
                    sold_out_img = detail_soup.select_one('img[src*="soldout"]')
                    
                    full_text = detail_soup.get_text()
                    
                    if sold_out_img or "補貨中" in full_text or "售完" in full_text:
                        stock_status = "缺貨"
                    
                except Exception as e:
                    logger.error(f"Error fetching product detail page: {e}")

            # 4. 偵測折價券與配件 (使用 helper)
            full_text_combined = html_content + product_html
            has_coupon = detect_coupon(full_text_combined)
            includes_accessories = detect_accessories(full_text_combined)

            result = {
                "price": price,
                "stock_status": stock_status,
                "product_url": product_url,
                "has_coupon": has_coupon,
                "cashback_note": None,  # MOMO 回饋通常是 MO幣，較難直接量化為現金回饋
                "includes_accessories": includes_accessories
            }

            logger.info(f"MOMO scraping result for {model} {capacity}: {result}")
            return result

        except Exception as e:
            logger.error(f"Error scraping MOMO for {model} {capacity}: {e}")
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