import json
import os
import asyncio
import re
from typing import Dict, List, Optional
from bs4 import BeautifulSoup
from loguru import logger
from .base import BaseScraper
from ..utils.helpers import (
    detect_accessories,
    convert_capacity_format,
    validate_model_match,
    validate_capacity_match,
    validate_ipad_brand_match,
    validate_watch_brand_match,
    is_accessory_product,
    is_refurbished_product
)
from urllib.parse import quote
from playwright.async_api import async_playwright
import redis

SOGI_PRODUCT_MAP_KEY = "sogi:apple:product_map"
SOGI_CACHE_TTL = 3600  # 1 小時


class SOGIScraper(BaseScraper):
    """
    Scraper for SOGI shopping site.
    使用 Redis 快取品牌頁產品地圖，避免多 Worker 重複爬取同一頁面。
    """

    def __init__(self):
        super().__init__("SOGI")
        self.base_url = "https://www.sogi.com.tw"
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", "6379"))
        self.redis_client = redis.Redis(host=redis_host, port=redis_port, db=0)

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

    async def _get_product_map(self) -> List[Dict]:
        """
        取得 SOGI Apple 品牌頁所有產品的 title→href 對應表。
        優先從 Redis 快取讀取，cache miss 才爬品牌頁。
        """
        try:
            cached = self.redis_client.get(SOGI_PRODUCT_MAP_KEY)
            if cached:
                product_map = json.loads(cached)
                logger.info(f"SOGI: Using cached product map from Redis ({len(product_map)} products)")
                return product_map
        except Exception as e:
            logger.warning(f"SOGI: Redis read failed, will fetch fresh: {e}")

        logger.info("SOGI: Cache miss, fetching brand page...")
        return await self._fetch_and_cache_product_map()

    async def _fetch_and_cache_product_map(self) -> List[Dict]:
        """
        爬取 SOGI Apple 品牌頁，解析所有產品 title→href，存入 Redis。
        捲動頁面確保 lazy-load 的產品都出現。
        """
        brand_url = f"{self.base_url}/brands/Apple/116"
        await self.fetch_page(brand_url)
        await self.page.wait_for_load_state('networkidle', timeout=15000)

        # 捲動到底部 3 次，確保 lazy-load 的產品都載入
        for _ in range(3):
            await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(1)

        html = await self.page.content()
        soup = BeautifulSoup(html, 'lxml')

        product_map = []
        for item in soup.select('div.mix-item'):
            link_elem = item.select_one('a[event-element-target]')
            if not link_elem:
                continue
            title = link_elem.get('event-element-target', '').strip()
            href = link_elem.get('href', '').strip()
            if title and href:
                product_map.append({"title": title, "href": href})

        logger.info(f"SOGI: Fetched {len(product_map)} products from brand page")

        if product_map:
            try:
                self.redis_client.setex(SOGI_PRODUCT_MAP_KEY, SOGI_CACHE_TTL, json.dumps(product_map, ensure_ascii=False))
                logger.info(f"SOGI: Product map stored in Redis (TTL={SOGI_CACHE_TTL}s)")
            except Exception as e:
                logger.warning(f"SOGI: Failed to store product map in Redis: {e}")

        return product_map

    async def scrape_product(self, model: str, capacity: str, official_price: int = 0) -> Dict:
        """
        Scrape SOGI for product information.
        分層邏輯：
        1. 識別產品大類 (iPhone, iPad, AirPods, Watch)
        2. 品牌頁清單比對型號 (iPhone/iPad 在此不比對容量)
        3. 產品詳情頁比對具體容量價格
        """
        try:
            # 1. 識別產品類別（四條獨立路徑）
            model_lower = model.lower()
            is_iphone = "iphone" in model_lower
            is_ipad = "ipad" in model_lower
            is_airpods = "airpods" in model_lower
            is_watch = any(kw in model_lower for kw in ["series", "watch", "ultra", "se3"])

            # 2. 取得產品地圖（Redis 快取或爬品牌頁）
            product_map = await self._get_product_map()

            if not product_map:
                logger.warning("SOGI: Product map is empty")
                return self._create_empty_result()

            # 3. 在清單中找符合產品
            sogi_product_url = None

            for entry in product_map:
                title_text = entry["title"]
                href = entry["href"]

                # 共用：過濾配件與福利品
                if is_accessory_product(title_text, model):
                    continue
                if is_refurbished_product(title_text):
                    continue

                # 四條獨立路徑
                if is_iphone:
                    # iPhone：只比對型號，品牌頁不比對容量
                    if not validate_model_match(title_text, model):
                        continue

                elif is_ipad:
                    # iPad：彈性匹配（容許品牌頁無螢幕尺寸資訊）
                    if not validate_ipad_brand_match(title_text, model):
                        continue

                elif is_airpods:
                    # AirPods：比對型號 + 容量（標準/降噪）
                    if not validate_model_match(title_text, model):
                        continue
                    if not validate_capacity_match(title_text, capacity):
                        continue

                elif is_watch:
                    # Watch：比對系列與連線類型，品牌頁不比對尺寸
                    if not validate_watch_brand_match(title_text, model):
                        continue

                else:
                    # 未知類別，用通用匹配
                    if not validate_model_match(title_text, model):
                        continue

                # 若走到這，代表初步匹配成功
                sogi_product_url = self.base_url + href if not href.startswith('http') else href
                logger.info(f"SOGI: Identified product link for {model}: {sogi_product_url}")
                break

            category_name = "iPhone" if is_iphone else "iPad" if is_ipad else "AirPods" if is_airpods else "Watch" if is_watch else "Unknown"
            if not sogi_product_url:
                logger.warning(f"No SOGI product link found for {model} (Category: {category_name})")
                return self._create_empty_result(status="缺貨")

            # 4. 進入商品詳情頁
            logger.info(f"Navigating to product page: {sogi_product_url}")
            product_html = await self.fetch_page(sogi_product_url)
            if not product_html:
                return self._create_empty_result()

            prod_soup = BeautifulSoup(product_html, 'lxml')

            # Watch 專屬：驗證詳情頁內容是否對應正確的產品
            # 防止 SOGI 品牌頁 href 指向舊產品頁面（如 Series 11 → Series 10）
            if is_watch:
                page_h1 = prod_soup.select_one('h1')
                page_h1_text = page_h1.get_text(strip=True) if page_h1 else ""
                if not validate_watch_brand_match(page_h1_text, model):
                    logger.warning(
                        f"SOGI Watch: Detail page mismatch! "
                        f"Expected '{model}', page H1='{page_h1_text}', URL={sogi_product_url}"
                    )
                    return self._create_empty_result(status="缺貨")
                logger.info(f"SOGI Watch: Detail page verified - H1='{page_h1_text}'")

            # 顏色資訊
            colors = []
            color_section = prod_soup.select_one('div.section-color')
            if color_section:
                for a in color_section.select('a'):
                    c_name = a.get_text(strip=True)
                    if c_name and "全部" not in c_name:
                        colors.append(c_name)

            if not colors:
                colors = ["標準色"]

            # 4. 提取價格（依產品類別分別處理）
            price_links = prod_soup.select('a[href*="/prices/"]')
            final_price = 0
            final_url = sogi_product_url
            found_capacity = False

            if is_iphone:
                # iPhone：用儲存容量（256GB）匹配 /prices/ 連結
                capacity_std = convert_capacity_format(capacity, "SOGI").upper()
                logger.debug(f"SOGI iPhone: Searching {len(price_links)} price links for '{capacity_std}'")
                final_price, final_url, found_capacity = self._match_price_by_capacity(
                    price_links, capacity_std, sogi_product_url
                )

            elif is_ipad:
                # iPad：用儲存容量（256GB）匹配 /prices/ 連結
                # 螢幕尺寸已在品牌頁匹配時處理（或 SOGI 單一頁面涵蓋所有尺寸）
                capacity_std = convert_capacity_format(capacity, "SOGI").upper()
                logger.debug(f"SOGI iPad: Searching {len(price_links)} price links for '{capacity_std}'")
                final_price, final_url, found_capacity = self._match_price_by_capacity(
                    price_links, capacity_std, sogi_product_url
                )

            elif is_airpods:
                # AirPods：容量為空字串，直接取第一個 /prices/ 連結
                capacity_std = convert_capacity_format(capacity, "SOGI").upper()
                if not capacity_std and price_links:
                    link = price_links[0]
                    href = link.get('href', '')
                    found_capacity = True
                    final_url = self.base_url + href if not href.startswith('http') else href
                    logger.info(f"SOGI AirPods: Using first price link: {href}")
                    final_price = self._extract_price_from_link(link)
                elif capacity_std:
                    # 有容量的 AirPods（如未來新款）
                    final_price, final_url, found_capacity = self._match_price_by_capacity(
                        price_links, capacity_std, sogi_product_url
                    )

            elif is_watch:
                # Watch：用尺寸（46MM）匹配 /prices/ 連結
                capacity_std = capacity.upper()  # "46mm" → "46MM"
                logger.debug(f"SOGI Watch: Searching {len(price_links)} price links for size '{capacity_std}'")
                final_price, final_url, found_capacity = self._match_price_by_capacity(
                    price_links, capacity_std, sogi_product_url
                )

            else:
                capacity_std = convert_capacity_format(capacity, "SOGI").upper()
                final_price, final_url, found_capacity = self._match_price_by_capacity(
                    price_links, capacity_std, sogi_product_url
                )

            if not found_capacity:
                all_links_info = [(l.get_text(strip=True), l.get('href', '')) for l in price_links]
                logger.warning(f"SOGI: No capacity match for '{capacity_std}'. Available links: {all_links_info}")
                # 嘗試從頁面主價格區塊抓取
                page_title = prod_soup.select_one('h1')
                if page_title and capacity_std and capacity_std in page_title.get_text(strip=True).upper():
                    main_price_elem = prod_soup.select_one('.price-main, .h2.text-primary')
                    if main_price_elem:
                        clean_p = re.sub(r'[^\d]', '', main_price_elem.get_text(strip=True))
                        if clean_p:
                            final_price = int(clean_p)

            # 5. 官方售價上限檢查
            if official_price and final_price and final_price > official_price:
                logger.warning(f"SOGI: Price {final_price} > official {official_price}, discarding")
                final_price = 0

            # 6. 判斷庫存與狀態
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
                "available_colors": colors
            }

            logger.info(f"SOGI Result for {model} {capacity}: {final_price} | Colors: {colors}")
            return result

        except Exception as e:
            logger.error(f"Error scraping SOGI: {e}")
            return self._create_empty_result()

    def _extract_price_from_link(self, link) -> int:
        """Extract price from a single price link element."""
        price_elem = link.select_one('.text-primary')
        raw_price = price_elem.get_text(strip=True) if price_elem else link.get_text(strip=True)
        clean_price_str = re.sub(r'[^\d]', '', raw_price)
        if clean_price_str:
            possible_prices = [int(p) for p in re.findall(r'\d+', clean_price_str)]
            valid_prices = [p for p in possible_prices if p > 1000]
            if valid_prices:
                return max(valid_prices)
        return 0

    def _match_price_by_capacity(self, price_links, capacity_std: str, default_url: str):
        """
        Match a capacity/size string against /prices/ links and extract price.

        Returns:
            Tuple of (price, url, found)
        """
        for link in price_links:
            link_text = link.get_text(strip=True).upper()
            href = link.get('href', '')
            href_upper = href.upper()

            logger.debug(f"SOGI: Checking price link - text='{link_text}', href='{href}'")

            # 彈性文字比對
            text_match = validate_capacity_match(link_text, capacity_std)
            # 備用：檢查 href URL slug
            href_match = capacity_std in href_upper

            if not (text_match or href_match):
                continue

            final_url = self.base_url + href if not href.startswith('http') else href
            match_method = "text" if text_match else "href"
            logger.info(f"SOGI: Capacity '{capacity_std}' matched via {match_method} - href='{href}'")

            price = self._extract_price_from_link(link)
            return price, final_url, True

        return 0, default_url, False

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
