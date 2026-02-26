import json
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
        prefix = "Apple " if "airpods" in model.lower() else ""
        search_query = f"{prefix}{model} {converted_capacity}".strip()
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

    async def scrape_product(self, model: str, capacity: str) -> Dict:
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

            # --- 策略 1: 嘗試 JSON-LD 解析 ---
            script_tag = soup.find("script", {"type": "application/ld+json"})
            product_items = []
            use_json = False

            if script_tag:
                try:
                    json_text = script_tag.string.strip()
                    # [FIX] 移除可能導致 JSON 解析失敗的控制字符
                    json_text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', json_text)
                    
                    json_data = json.loads(json_text)
                    # MOMO 的 JSON 結構有時是直接的 ItemList，有時包在 mainEntity
                    if json_data.get('@type') == 'ItemList':
                        product_items = json_data.get("itemListElement", [])
                    else:
                        product_items = json_data.get("mainEntity", {}).get("itemListElement", [])
                    
                    if product_items:
                        use_json = True
                        logger.info(f"Using JSON-LD data, found {len(product_items)} products")
                except Exception as e:
                    logger.warning(f"JSON-LD parsing failed: {e}")

            # --- 策略 2: 如果 JSON 失敗，使用 HTML 解析 (主要修復點) ---
            if not use_json or not product_items:
                logger.info("Falling back to HTML parsing")
                
                # [FIX] 擴充選擇器，確保能抓到列表項目
                html_items = soup.select('.searchPrdList > li, .listArea ul > li, #BodyBase li, div.searchPrdListArea ul li')
                logger.info(f"Found {len(html_items)} products via HTML")

                if not html_items:
                    return self._create_empty_result(status="缺貨")

                target_product_elem = None
                
                # 遍歷搜尋結果
                for item in html_items:
                    # 抓取標題
                    title_elem = item.select_one('.prdName, h3.prdName, div.prdName, .goodsName, .title')
                    if title_elem:
                        title_text = title_elem.get_text(strip=True)
                    else:
                        # 嘗試從連結的 title 屬性獲取
                        link_container = item.select_one('div.goodsUrl')
                        link_check = link_container.select_one('a') if link_container else item.select_one('a.goodsUrl')
                        
                        if link_check and link_check.get('title'):
                            title_text = link_check.get('title')
                        else:
                            # 最後手段：直接找 li 下的第一個 img 的 alt
                            img_check = item.select_one('img')
                            if img_check and img_check.get('alt'):
                                title_text = img_check.get('alt')
                            else:
                                continue

                    # 精確模型匹配（避免 iPhone 17 匹配到 iPhone 17 Pro）
                    if not validate_model_match(title_text, model):
                        logger.debug(f"MOMO: Model mismatch - title '{title_text}' vs model '{model}'")
                        continue

                    # 容量匹配
                    if not validate_capacity_match(title_text, capacity):
                        logger.debug(f"MOMO: Capacity mismatch - title '{title_text}' vs capacity '{capacity}'")
                        continue

                    # 排除配件
                    if is_accessory_product(title_text, model):
                        logger.debug(f"MOMO: Accessory detected - '{title_text}'")
                        continue

                    # 排除福利品
                    if is_refurbished_product(title_text):
                        continue

                    # 檢查價格
                    price_elem = item.select_one('.price b, .money .price, .price, .priceArea, span.price')
                    if price_elem:
                        price = self._clean_price(price_elem.get_text(strip=True))
                        if price and price > 100000:
                            continue
                    else:
                        continue

                    target_product_elem = item
                    break

                if not target_product_elem:
                    logger.warning(f"No matching product found in HTML list for {model}")
                    return self._create_empty_result(status="缺貨")

                # 提取資訊
                price_elem = target_product_elem.select_one('.price b, .money .price, .price, .priceArea, span.price')
                price = self._clean_price(price_elem.get_text(strip=True)) if price_elem else None

                # [FIX] 修正 URL 提取邏輯
                product_url = None
                
                # 方法 A: 新結構
                link_container = target_product_elem.select_one('div.goodsUrl')
                if link_container:
                    link_elem = link_container.select_one('a')
                    if link_elem and link_elem.get('href'):
                        product_url = link_elem.get('href')

                # 方法 B: 舊結構
                if not product_url:
                    link_elem = target_product_elem.select_one('a.goodsUrl')
                    if link_elem and link_elem.get('href'):
                        product_url = link_elem.get('href')
                
                # 方法 C: 暴力法
                if not product_url:
                    links = target_product_elem.select('a')
                    for link in links:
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

                # 檢查庫存（HTML 模式）
                # [FIX] 根據指示：顯示 "速" 代表有貨、沒顯示則代表沒貨
                stock_status = "缺貨" # 預設為缺貨

                # 1. 檢查 .iconArea 內的文字 (對應 <div class="iconArea"><i>速</i>...</div>)
                icon_area = target_product_elem.select_one('.iconArea')
                if icon_area and '速' in icon_area.get_text():
                    stock_status = "現貨"
                
                # 2. 檢查圖片標籤 (針對舊版面或圖片式 Icon)
                # 如果尚未判定為現貨，再檢查圖片
                if stock_status == "缺貨":
                    icon_imgs = target_product_elem.select('img.iconArea, img.statusIcon, img')
                    for img in icon_imgs:
                        alt_text = img.get('alt', '') or img.get('title', '')
                        if '速' in alt_text or '快速到貨' in alt_text:
                            stock_status = "現貨"
                            break

                item_text = target_product_elem.get_text()

                # 進入內頁檢查詳細資訊 (二次確認)
                has_coupon = False
                includes_accessories = False

                if product_url:
                    try:
                        product_html = await self.fetch_page(product_url)
                        if product_html:
                            detail_soup = BeautifulSoup(product_html, 'lxml')
                            full_text = detail_soup.get_text()

                            # 內頁若明確寫售完，則覆蓋狀態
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

                logger.info(f"MOMO scraping result (HTML mode) for {model} {capacity}: {result}")
                return result

            # --- JSON 模式處理邏輯 (如果上面 JSON 解析成功) ---
            target_product_data = None

            for item in product_items:
                title_text = item.get("name", "")

                # 精確模型匹配
                if not validate_model_match(title_text, model):
                    continue

                # 容量匹配
                if not validate_capacity_match(title_text, capacity):
                    continue

                # 排除配件
                if is_accessory_product(title_text, model):
                    continue

                # 排除福利品
                if is_refurbished_product(title_text):
                    continue

                price = self._clean_price(item.get("offers", {}).get("price"))
                if price and price > 100000:
                    continue

                target_product_data = item
                break

            if not target_product_data:
                return self._create_empty_result(status="缺貨")

            price = self._clean_price(target_product_data.get("offers", {}).get("price"))
            product_url = target_product_data.get("url")

            # JSON URL 補救措施
            if not product_url:
                product_url = target_product_data.get("offers", {}).get("url")

            # 確保 URL 是絕對路徑
            if product_url and not product_url.startswith('http'):
                 product_url = f"{self.base_url}{product_url}"

            # 庫存判斷 (JSON 模式維持原樣，或可考慮如果 JSON 沒資料則依賴內頁)
            stock_status = "現貨"
            availability = target_product_data.get("offers", {}).get("availability")
            if availability and availability != "https://schema.org/InStock":
                stock_status = "缺貨"
            
            if "登記" in target_product_data.get("name", ""):
                stock_status = "缺貨"

            # 內頁檢查
            has_coupon = False
            includes_accessories = False

            if product_url:
                try:
                    product_html = await self.fetch_page(product_url)
                    if product_html:
                        detail_soup = BeautifulSoup(product_html, 'lxml')
                        full_text = detail_soup.get_text()

                        if "登記" in full_text and "購買" not in full_text:
                             stock_status = "缺貨"
                        if "補貨中" in full_text or "售完" in full_text:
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
                "cashback_note": None,
                "includes_accessories": includes_accessories
            }

            logger.info(f"MOMO scraping result for {model} {capacity}: {result}")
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