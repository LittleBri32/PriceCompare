import re
from typing import Optional
from loguru import logger


def parse_price(price_str: str) -> Optional[int]:
    """
    Extract numeric price from string.
    Examples:
        "NT$29,900" -> 29900
        "$29900" -> 29900
        "29,900元" -> 29900
        "29900" -> 29900
    """
    if not price_str:
        return None

    try:
        # Remove currency symbols, commas, and Chinese characters
        cleaned = re.sub(r'[NT$元,\s]', '', price_str)
        # Extract numeric value
        match = re.search(r'\d+', cleaned)
        if match:
            return int(match.group())
        return None
    except Exception as e:
        logger.error(f"Error parsing price '{price_str}': {e}")
        return None


def detect_stock_status(html_text: str) -> str:
    """
    Detect stock status from HTML text.
    Returns: '現貨', '預購', or '缺貨'
    """
    if not html_text:
        return "缺貨"

    text_lower = html_text.lower()

    # Check for specific keywords
    if any(keyword in html_text for keyword in ["現貨", "有貨", "可出貨", "立即出貨"]):
        return "現貨"
    elif any(keyword in html_text for keyword in ["預購", "預訂", "預計出貨"]):
        return "預購"
    elif any(keyword in html_text for keyword in ["缺貨", "已售完", "補貨中", "無庫存", "not available", "out of stock"]):
        return "缺貨"

    # Default to 現貨 if no specific keyword found
    return "現貨"


def detect_coupon(html_text: str) -> bool:
    """
    Detect if there are coupons available (for MOMO).
    """
    if not html_text:
        return False

    coupon_keywords = ["優惠券", "折價券", "折扣碼", "coupon", "折抵", "可使用"]
    return any(keyword in html_text for keyword in coupon_keywords)


def extract_cashback(html_text: str) -> Optional[str]:
    """
    Extract cashback information (for Coupang).
    Returns: Cashback note if found, None otherwise
    """
    if not html_text:
        return None

    # Look for cashback patterns
    patterns = [
        r'回饋\s*(\d+)\s*[%％]',  # 回饋 5%
        r'回饋\s*(\d+)\s*元',     # 回饋 100元
        r'酷澎幣\s*(\d+)',        # 酷澎幣 50
    ]

    for pattern in patterns:
        match = re.search(pattern, html_text)
        if match:
            return f"回饋 {match.group(1)}"

    # General cashback detection
    if "酷澎幣" in html_text or "回饋" in html_text:
        return "有回饋"

    return None


def detect_accessories(html_text: str) -> bool:
    """
    Detect if product includes accessories.
    """
    if not html_text:
        return False

    accessory_keywords = ["含配件", "贈品", "贈送", "加贈", "組合"]
    return any(keyword in html_text for keyword in accessory_keywords)


def validate_price(price: int, official_price: int, threshold: float = 2.0) -> bool:
    """
    Validate if scraped price is reasonable.
    Returns False if price is suspiciously high (> threshold * official_price)
    """
    if price <= 0:
        return False
    if price > official_price * threshold:
        logger.warning(f"Price {price} seems too high compared to official price {official_price}")
        return False
    return True
