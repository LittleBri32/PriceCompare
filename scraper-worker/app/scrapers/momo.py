from typing import Dict, Optional
import re
from bs4 import BeautifulSoup
from loguru import logger
from urllib.parse import quote, urljoin
from .base import BaseScraper
from ..utils.helpers import (
    detect_coupon,
    detect_accessories,
    convert_capacity_format,
    is_refurbished_product,
    validate_model_match,
    validate_capacity_match,
    is_accessory_product
)

class MOMOScraper(BaseScraper):
    """Scraper for MOMO shopping site"""

    def __init__(self):
        super().__init__("MOMO")
        self.base_url = "https://www.momoshop.com.tw"

    def build_search_url(self, model: str, capacity: str) -> str:
        """
        Build MOMO search URL.
        Important: MOMO requires "256G" format, not "256GB"
        """
        converted_capacity = convert_capacity_format(capacity, "MOMO")
        # Remove Apple prefix, especially for AirPods to find better third-party bundle deals
        search_query = f"{model} {converted_capacity}".strip()
        encoded_query = quote(search_query)
        # searchType=1 代表以相關度排序
        return f"{self.base_url}/search/searchShop.jsp?keyword={encoded_query}&searchType=1"

    def _clean_price(self, price_str: str) -> Optional[int]:
        if not price_str: return None
        # 移除逗號和其他非數字字符
        cleaned = re.sub(r'[^\d]', '', str(price_str))
        try:
            return int(cleaned)
        except (ValueError, TypeError):
            return None

    async def scrape_product(self, model: str, capacity: str, official_price: int = 0) -> Dict:
        """
        Scrape MOMO for product information.
        """
        try:
            search_url = self.build_search_url(model, capacity)
            logger.info(f"Searching MOMO: {search_url}")

            html_content = await self.fetch_page(search_url)
            if not html_content:
                return self._create_empty_result()

            soup = BeautifulSoup(html_content, 'lxml')

            # 使用 HTML 解析取得完整搜尋結果（JSON-LD 資料集有限且不保證包含最低價）
            html_items = soup.select('.searchPrdList > li, .listArea ul > li, #BodyBase li, div.searchPrdListArea ul li')
            logger.info(f"Found {len(html_items)} products via HTML")

            if not html_items:
                return self._create_empty_result(status="缺貨")

            candidates = []

            for item in html_items:
                title_elem = item.select_one('.prdName, h3.prdName, div.prdName, .goodsName, .title')
                if title_elem:
                    title_text = title_elem.get_text(strip=True)
                else:
                    link_container = item.select_one('div.goodsUrl')
                    link_check = link_container.select_one('a') if link_container else item.select_one('a.goodsUrl')

                    if link_check and link_check.get('title'):
                        title_text = link_check.get('title')
                    else:
                        img_check = item.select_one('img')
                        if img_check and img_check.get('alt'):
                            title_text = img_check.get('alt')
                        else:
                            continue

                if not validate_model_match(title_text, model):
                    continue
                if not validate_capacity_match(title_text, capacity):
                    continue
                if is_refurbished_product(title_text):
                    continue

                price_elem = item.select_one('.price b, .money .price, .price, .priceArea, span.price')
                if not price_elem:
                    continue
                price = self._clean_price(price_elem.get_text(strip=True))
                if not price or price > 100000:
                    continue

                # Pass price and official_price to enable price-floor protection mechanism
                if is_accessory_product(title_text, model, price=price, official_price=official_price):
                    continue

                # 官方售價上限
                if official_price and price > official_price:
                    logger.debug(f"MOMO: Price {price} > official {official_price}, skipping '{title_text}'")
                    continue

                candidates.append({"elem": item, "price": price})

            if not candidates:
                logger.warning(f"No matching product found in HTML list for {model}")
                return self._create_empty_result(status="缺貨")

            # 取最低價候選
            best = min(candidates, key=lambda x: x["price"])
            target_product_elem = best["elem"]
            logger.info(f"MOMO: Picked cheapest from {len(candidates)} candidates: {best['price']}")

            price_elem = target_product_elem.select_one('.price b, .money .price, .price, .priceArea, span.price')
            price = self._clean_price(price_elem.get_text(strip=True)) if price_elem else None

            product_url = None
            link_container = target_product_elem.select_one('div.goodsUrl')
            if link_container:
                link_elem = link_container.select_one('a')
                if link_elem and link_elem.get('href'):
                    product_url = link_elem.get('href')

            if not product_url:
                link_elem = target_product_elem.select_one('a.goodsUrl')
                if link_elem and link_elem.get('href'):
                    product_url = link_elem.get('href')

            if not product_url:
                for link in target_product_elem.select('a'):
                    href = link.get('href', '')
                    if href and 'goodsDetail' in href and 'javascript' not in href:
                        product_url = href
                        break

            if product_url:
                if not product_url.startswith('http'):
                    if not product_url.startswith('/'):
                        product_url = '/' + product_url
                    product_url = f"{self.base_url}{product_url}"
            else:
                logger.error("Failed to extract URL from HTML element")

            stock_status = "缺貨"
            icon_area = target_product_elem.select_one('.iconArea')
            if icon_area and '速' in icon_area.get_text():
                stock_status = "現貨"

            if stock_status == "缺貨":
                for img in target_product_elem.select('img.iconArea, img.statusIcon, img'):
                    alt_text = img.get('alt', '') or img.get('title', '')
                    if '速' in alt_text or '快速到貨' in alt_text:
                        stock_status = "現貨"
                        break

            item_text = target_product_elem.get_text()
            has_coupon = False
            includes_accessories = False

            if product_url:
                try:
                    product_html = await self.fetch_page(product_url)
                    if product_html:
                        detail_soup = BeautifulSoup(product_html, 'lxml')
                        full_text = detail_soup.get_text()

                        if "售完" in full_text or "補貨中" in full_text:
                            stock_status = "缺貨"

                        has_coupon = detect_coupon(full_text)
                        includes_accessories = detect_accessories(full_text)
                except Exception as e:
                    logger.error(f"Error fetching MOMO detail: {e}")

            result = {
                "price": price,
                "stock_status": stock_status,
                "product_url": product_url,
                "has_coupon": has_coupon,
                "cashback_note": "mo幣回饋" if "mo幣" in item_text else None,
                "includes_accessories": includes_accessories
            }

            logger.info(f"MOMO result for {model} {capacity}: {result}")
            return result


        except Exception as e:
            logger.error(f"Error scraping MOMO for {model} {capacity}: {e}")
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