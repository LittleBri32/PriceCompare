import re
from typing import Optional, Tuple, List
from loguru import logger


# Product aliases mapping (產品別名映射)
PRODUCT_ALIASES = {
    # iPad aliases
    "iPad11 11吋": ["iPad11 11吋", "iPad A16", "iPad11"],
    "iPad11 13吋": ["iPad11 13吋", "iPad A16", "iPad11"],
    "iPad Air 7 (M3) 11吋": ["iPad Air 7", "iPad Air M3 11吋", "iPad Air 7 11吋"],
    "iPad Air 7 (M3) 13吋": ["iPad Air 7", "iPad Air M3 13吋", "iPad Air 7 13吋"],
    # Watch aliases - 零售商可能使用不同的命名方式
    "Series 11 Wi-Fi": ["Apple Watch Series 11", "Watch Series 11", "Series 11 GPS", "Apple Watch 11"],
    "SE3 GPS": ["Apple Watch SE3", "Watch SE3", "Apple Watch SE 3", "Watch SE 3 GPS", "Apple Watch SE3 GPS"],
    "Ultra 3 LTE": ["Apple Watch Ultra 3", "Watch Ultra 3", "Apple Watch Ultra3", "Ultra 3 GPS+Cellular"],
}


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


def convert_capacity_format(capacity: str, retailer: str) -> str:
    """
    Convert capacity format based on retailer requirements.

    Rules:
    - PChome & MOMO: Use "256G" instead of "256GB"
    - Coupang & SOGI: Use "256GB"

    Args:
        capacity: Original capacity string (e.g., "256GB", "42mm", "標準")
        retailer: Retailer name (MOMO, PChome, Coupang, SOGI)

    Returns:
        Converted capacity string
    """
    retailer_upper = retailer.upper()

    # Only convert storage capacities (GB, TB)
    if "GB" in capacity or "TB" in capacity:
        if retailer_upper in ["PCHOME", "MOMO"]:
            # Convert 256GB -> 256G, 1TB -> 1T
            capacity = capacity.replace("GB", "G").replace("TB", "T")
        elif retailer_upper in ["COUPANG", "SOGI"]:
            # Ensure GB/TB format (already standard)
            if capacity.endswith("G") and not capacity.endswith("GB"):
                capacity = capacity.replace("G", "GB")
            if capacity.endswith("T") and not capacity.endswith("TB"):
                capacity = capacity.replace("T", "TB")

    return capacity


def is_refurbished_product(title: str) -> bool:
    """
    Detect if product is refurbished/second-hand (福利品).

    Args:
        title: Product title text

    Returns:
        True if product is refurbished, False otherwise
    """
    if not title:
        return False

    refurbished_keywords = [
        "福利品", "二手", "整新", "展示機", "Demo",
        "refurbished", "used", "官翻", "翻新"
    ]

    return any(keyword.lower() in title.lower() for keyword in refurbished_keywords)


# Model suffix list for exact matching
# These are product line identifiers that distinguish different models
MODEL_SUFFIXES = ["pro", "max", "plus", "ultra", "mini", "fe", "air"]

# Connectivity suffixes for Watch products - these must match exactly if present in model
CONNECTIVITY_SUFFIXES = ["gps", "lte", "wifi", "wi-fi", "cellular"]


def validate_model_match(title: str, model: str) -> bool:
    """
    Validate if title matches the exact model (avoiding iPhone 17 matching iPhone 17 Pro).

    Rules:
    - All words in model must appear in title
    - No extra suffix words (Pro, Max, Plus, Ultra, Mini, Air) unless specified in model
    - For Watch: GPS/LTE/WiFi must match if specified in model

    Examples:
        validate_model_match("iPhone 17 256GB", "iPhone 17") -> True
        validate_model_match("iPhone 17 Pro 256GB", "iPhone 17") -> False (has extra "Pro")
        validate_model_match("iPhone 17 Pro 256GB", "iPhone 17 Pro") -> True
        validate_model_match("Apple Watch SE3 GPS 44mm", "SE3 GPS") -> True
        validate_model_match("Apple Watch Ultra 3 LTE", "Ultra 3 LTE") -> True
    """
    if not title or not model:
        return False

    title_lower = title.lower()
    model_lower = model.lower()

    # Normalize "wi-fi" to "wifi" for consistency
    title_lower = title_lower.replace("wi-fi", "wifi")
    model_lower = model_lower.replace("wi-fi", "wifi")

    # Get model words
    model_words = model_lower.split()

    # Check all model words are in title
    if not all(word in title_lower for word in model_words):
        return False

    # Get suffixes in model
    model_suffixes = set(s for s in MODEL_SUFFIXES if s in model_lower)

    # Check for extra model suffixes in title that aren't in model
    import re
    for suffix in MODEL_SUFFIXES:
        # Skip if this suffix is part of the model
        if suffix in model_suffixes:
            continue

        # Check if suffix appears as a separate word in title
        if re.search(rf'\b{suffix}\b', title_lower):
            logger.debug(f"Model mismatch: title '{title}' has extra suffix '{suffix}' not in model '{model}'")
            return False

    # Check connectivity suffixes (GPS/LTE/WiFi) - these must match exactly for Watch products
    model_connectivity = [s for s in CONNECTIVITY_SUFFIXES if s in model_lower]
    if model_connectivity:
        # Model specifies connectivity, title must have it too
        for conn in model_connectivity:
            if conn not in title_lower:
                logger.debug(f"Model mismatch: title '{title}' missing connectivity '{conn}' from model '{model}'")
                return False

    return True


def validate_capacity_match(title: str, capacity: str) -> bool:
    """
    Validate if title contains the correct capacity.

    Handles different formats:
    - 256GB, 256G, 256 GB -> all match "256GB"
    - 1TB, 1T, 1 TB -> all match "1TB"
    - 42mm, 46mm -> match watch sizes
    - 標準, 主動降噪款 -> skip validation (AirPods variants)

    Examples:
        validate_capacity_match("iPhone 17 256GB", "256GB") -> True
        validate_capacity_match("iPhone 17 256G", "256GB") -> True
        validate_capacity_match("iPhone 17 512GB", "256GB") -> False
    """
    if not title or not capacity:
        return False

    # Skip validation for non-storage capacities (AirPods variants)
    if capacity in ["標準", "主動降噪款"]:
        return True

    title_lower = title.lower()
    capacity_lower = capacity.lower()

    # Normalize capacity to check
    # Extract numeric part and unit
    import re
    match = re.match(r'(\d+)\s*(gb|g|tb|t|mm)', capacity_lower)
    if not match:
        # Can't parse capacity, skip validation
        return True

    num = match.group(1)
    unit = match.group(2)

    # Normalize unit
    if unit in ['g', 'gb']:
        unit_variants = [f'{num}gb', f'{num}g', f'{num} gb', f'{num} g']
    elif unit in ['t', 'tb']:
        unit_variants = [f'{num}tb', f'{num}t', f'{num} tb', f'{num} t']
    elif unit == 'mm':
        unit_variants = [f'{num}mm', f'{num} mm']
    else:
        return True

    # Check if any variant exists in title
    if any(variant in title_lower for variant in unit_variants):
        return True

    logger.debug(f"Capacity mismatch: title '{title}' does not contain capacity '{capacity}'")
    return False


def is_accessory_product(title: str, model: str) -> bool:
    """
    Check if product is an accessory (case, screen protector, etc.) rather than the main product.

    Args:
        title: Product title
        model: Expected product model (e.g., "iPhone 17 Pro")

    Returns:
        True if product is an accessory, False if it's the main product

    Examples:
        is_accessory_product("iPhone 17 Pro 256GB", "iPhone 17 Pro") -> False
        is_accessory_product("iPhone 17 Pro 手機殼", "iPhone 17 Pro") -> True
        is_accessory_product("iPhone 17 Pro 保護貼", "iPhone 17 Pro") -> True
    """
    if not title:
        return False

    title_lower = title.lower()

    # Accessory keywords that indicate the product is NOT the phone/tablet itself
    accessory_keywords = [
        # Chinese accessory names
        "手機殼", "保護殼", "保護套", "皮套", "背蓋",
        "保護貼", "玻璃貼", "螢幕貼", "鋼化膜",
        "充電線", "傳輸線", "充電器", "充電頭", "豆腐頭",
        "耳機", "耳機套",  # Note: Be careful with AirPods
        "支架", "手機架", "車架",
        "行動電源", "背夾電池",
        "收納包", "收納盒",
        "鍵盤", "觸控筆", "筆套",
        "貼紙", "裝飾",
        # English accessory names
        "case", "cover", "screen protector", "tempered glass",
        "cable", "charger", "adapter",
        "stand", "mount", "holder",
        "power bank", "battery case",
        "keyboard", "stylus", "pencil grip",
    ]

    for keyword in accessory_keywords:
        if keyword in title_lower:
            logger.debug(f"Accessory detected: title '{title}' contains '{keyword}'")
            return True

    return False


def is_dealer_listing(price: int, official_price: int) -> bool:
    """
    Detect if listing is from a dealer (經銷放盤) rather than for consumers.

    Rule: If price is in the range of 100,000+ and significantly higher than official price,
    it's likely a dealer listing (放盤), not for end consumers.

    Args:
        price: Listed price
        official_price: Official retail price

    Returns:
        True if it appears to be a dealer listing
    """
    if price is None:
        return False

    # Dealer listings typically:
    # 1. Are very high (100,000+)
    # 2. Much higher than official price (> 3x)
    if price >= 100000 and price > official_price * 3:
        logger.warning(f"Price {price} appears to be dealer listing (放盤), not for consumers")
        return True

    return False


def detect_momo_stock_indicators(html_text: str) -> Tuple[bool, bool]:
    """
    Detect MOMO-specific stock indicators.

    MOMO rules:
    - 右下角顯示 "速" = 有貨 (in stock)
    - 右下角顯示 "登記" = 缺貨 (out of stock)

    Args:
        html_text: HTML content to search

    Returns:
        Tuple of (has_speed_indicator, has_register_indicator)
    """
    if not html_text:
        return False, False

    has_speed = "速" in html_text
    has_register = "登記" in html_text

    return has_speed, has_register


def get_product_search_terms(model: str) -> List[str]:
    """
    Get all possible search terms for a product, including aliases.

    Args:
        model: Product model name

    Returns:
        List of search terms to try (original model first, then aliases)

    Example:
        >>> get_product_search_terms("iPad11 11吋")
        ["iPad11 11吋", "iPad A16", "iPad11"]
    """
    # Start with the original model
    search_terms = [model]

    # Check if model has aliases defined
    if model in PRODUCT_ALIASES:
        aliases = PRODUCT_ALIASES[model]
        # Add aliases, avoiding duplicates
        for alias in aliases:
            if alias not in search_terms:
                search_terms.append(alias)

    return search_terms
