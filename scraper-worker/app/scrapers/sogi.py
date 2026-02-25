from typing import Dict, List, Optional
from bs4 import BeautifulSoup
from loguru import logger
from .base import BaseScraper
from ..utils.helpers import (
    detect_accessories,
    convert_capacity_format,
    validate_model_match,
    validate_capacity_match,
    is_accessory_product,
    is_refurbished_product
)
from urllib.parse import quote
from playwright.async_api import async_playwright
import re

class SOGIScraper(BaseScraper):
    """
    Scraper for SOGI shopping site.
    Updated based on HackMD '公版商品資料表-標準格式說明' for correct selectors.
    """

    def __init__(self):
        super().__init__("SOGI")
        self.base_url = "https://www.sogi.com.tw"

    async def init_browser(self):
        """Override to bypass SOGI's anti-bot 403 detection."""
        try:
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(
                headless=True,
                args=['--disable-blink-features=AutomationControlled']
            )
            context = await self.browser.new_context(
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                extra_http_headers={
                    'Accept-Language': 'zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                }
            )
            await context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.page = await context.new_page()
            logger.info(f"Browser initialized for {self.retailer_name} (stealth mode)")
        except Exception as e:
            logger.error(f"Failed to initialize browser for {self.retailer_name}: {e}")
            raise

    def build_search_url(self, model: str, capacity: str) -> str:
        """Build SOGI search URL."""
        converted_capacity = convert_capacity_format(capacity, "SOGI")
        search_query = f"{model} {converted_capacity}"
        encoded_query = quote(search_query)
        return f"{self.base_url}/search?key={encoded_query}"

    def _get_brand_url(self, model: str) -> str:
        """
        根據 SOGI 實際 URL 格式：/brands/{BrandName}/{NumericID}
        例如 Apple 品牌頁為 https://www.sogi.com.tw/brands/Apple/116
        """
        model_lower = model.lower()
        brands = {
            "iphone": ("Apple", "116"), "ipad": ("Apple", "116"), 
        }

        for key, (brand_name, brand_id) in brands.items():
            if key in model_lower:
                if brand_id:
                    return f"{self.base_url}/brands/{brand_name}/{brand_id}"
                else:
                    return f"{self.base_url}/brands/{brand_name}"
        return f"{self.base_url}/brands"

    async def scrape_product(self, model: str, capacity: str) -> Dict:
        """
        Scrape SOGI for product information using HackMD defined selectors.
        """
        try:
            # 1. 進入品牌列表頁
            target_url = self._get_brand_url(model)
            logger.info(f"Visiting SOGI Brand Page: {target_url}")

            html_content = await self.fetch_page(target_url)
            if not html_content:
                return self._create_empty_result()

            # 等待 JS 動態渲染完成（SOGI 為 SPA，domcontentloaded 不夠）
            await self.page.wait_for_load_state('networkidle', timeout=15000)
            html_content = await self.page.content()

            soup = BeautifulSoup(html_content, 'lxml')
            
            product_items = soup.select('div.mix-item')
            
            sogi_product_url = None

            # 2. 在列表頁尋找正確型號
            for item in product_items:
                # 產品名稱在 <a event-element-target="..."> 屬性中
                link_elem = item.select_one('a[event-element-target]')
                if not link_elem:
                    continue

                title_text = link_elem.get('event-element-target', '').strip()
                if not title_text:
                    continue

                if not validate_model_match(title_text, model):
                    logger.debug(f"SOGI: Model mismatch - title '{title_text}' vs model '{model}'")
                    continue

                # 排除配件
                if is_accessory_product(title_text, model):
                    logger.debug(f"SOGI: Accessory detected - '{title_text}'")
                    continue

                # 排除福利品
                if is_refurbished_product(title_text):
                    continue

                href = link_elem.get('href', '')
                if href:
                    sogi_product_url = self.base_url + href if not href.startswith('http') else href
                    break

            if not sogi_product_url:
                logger.warning(f"No SOGI product link found for {model} in mix-item list")
                return self._create_empty_result(status="缺貨")

            # 3. 進入商品詳情頁
            logger.info(f"Navigating to product page: {sogi_product_url}")
            product_html = await self.fetch_page(sogi_product_url)
            if not product_html:
                return self._create_empty_result()

            prod_soup = BeautifulSoup(product_html, 'lxml')
            
            # [HackMD 修正點 3] 資料來源：商品詳情 - 顏色
            # 文件指定：從 <div class="text-center section-color"> 內的 <a> 提取
            colors = []
            color_section = prod_soup.select_one('div.section-color')
            if color_section:
                for a in color_section.select('a'):
                    c_name = a.get_text(strip=True)
                    # 文件要求：跳過「全部」選項
                    if c_name and "全部" not in c_name:
                        colors.append(c_name)
            
            if not colors:
                colors = ["標準色"] # 若無顏色區塊，設為預設值

            # 4. 提取價格 (針對特定容量)
            # SOGI 頁面通常有多個容量按鈕，需找到對應容量的價格
            capacity_std = convert_capacity_format(capacity, "SOGI").upper()
            
            # 尋找包含容量文字的價格連結/按鈕
            # 這裡搜尋所有價格相關連結
            price_links = prod_soup.select('a[href*="/prices/"]')
            
            final_price = 0
            final_url = sogi_product_url
            found_capacity = False

            for link in price_links:
                link_text = link.get_text(strip=True).upper()
                
                # 比對容量 (例如 "256GB")
                if capacity_std in link_text:
                    found_capacity = True
                    href = link.get('href', '')
                    final_url = self.base_url + href if not href.startswith('http') else href
                    
                    # [HackMD 修正點 4] 價格處理
                    # 文件要求：從價格標籤提取，移除貨幣符號和分隔符
                    # 嘗試抓取 .text-primary (通常是價格顏色)
                    price_elem = link.select_one('.text-primary')
                    raw_price = price_elem.get_text(strip=True) if price_elem else link_text
                    
                    # 移除非數字字符 (保留數字)
                    clean_price_str = re.sub(r'[^\d]', '', raw_price)
                    
                    if clean_price_str:
                        # 找出字串中所有的數字群組
                        # 避免抓到 "256" (容量) 當作價格，通常價格是比較大的數字
                        possible_prices = [int(p) for p in re.findall(r'\d+', clean_price_str)]
                        valid_prices = [p for p in possible_prices if p > 1000] # 假設手機價格 > 1000
                        
                        if valid_prices:
                            final_price = max(valid_prices)
                    
                    break

            if not found_capacity:
                # 若找不到該容量按鈕，可能只有單一規格或缺貨
                logger.warning(f"Capacity {capacity} not explicitly found, checking main price.")
                # 嘗試直接抓取頁面主價格 (若頁面標題包含該容量)
                page_title = prod_soup.select_one('h1')
                if page_title and capacity_std in page_title.get_text(strip=True).upper():
                     # 嘗試抓取主價格區塊
                     main_price_elem = prod_soup.select_one('.price-main, .h2.text-primary')
                     if main_price_elem:
                         clean_p = re.sub(r'[^\d]', '', main_price_elem.get_text(strip=True))
                         if clean_p:
                             final_price = int(clean_p)

            # 5. 判斷庫存與狀態
            stock_status = "現貨"
            if not final_price or final_price == 0:
                stock_status = "缺貨"
            
            page_text = prod_soup.get_text()
            if "停產" in page_text or "暫無報價" in page_text:
                stock_status = "缺貨"

            # 6. 回傳結果
            result = {
                "price": final_price if final_price > 0 else None,
                "stock_status": stock_status,
                "product_url": final_url,
                "has_coupon": False,
                "cashback_note": None,
                "includes_accessories": detect_accessories(page_text),
                # 根據 HackMD 文件「每行唯一性」，雖然這裡回傳單一 Dict，
                # 但我們附上顏色列表，供上層邏輯展開成多筆資料
                "available_colors": colors 
            }

            logger.info(f"SOGI Result for {model} {capacity}: {final_price} | Colors: {colors}")
            return result

        except Exception as e:
            logger.error(f"Error scraping SOGI: {e}")
            return self._create_empty_result()

    def _create_empty_result(self, status="缺貨") -> Dict:
        return {
            "price": None,
            "stock_status": status,
            "product_url": None,
            "has_coupon": False,
            "cashback_note": None,
            "includes_accessories": False,
            "available_colors": []
        }