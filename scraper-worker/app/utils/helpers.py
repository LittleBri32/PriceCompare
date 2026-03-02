import re
from typing import Optional, Tuple, List
from loguru import logger


# Product aliases mapping (產品別名映射)
PRODUCT_ALIASES = {
    # iPad aliases - Key 必須與資料庫中的 model 欄位完全一致
    "iPad 11 11吋 (2025)": ["iPad 11", "iPad 11吋", "iPad 2025", "iPad A16"],
    "iPad 11 13吋 (2025)": ["iPad 11", "iPad 13吋", "iPad 2025", "iPad A16"],
    "iPad 10 10.9吋 (2022)": ["iPad 10", "iPad 10.9", "iPad 2022"],
    "iPad Air 7 (M3) 11吋": ["iPad Air 7", "iPad Air M3 11吋", "iPad Air 7 11吋", "iPad Air M3"],
    "iPad Air 7 (M3) 13吋": ["iPad Air 7", "iPad Air M3 13吋", "iPad Air 7 13吋", "iPad Air M3"],
    "iPad Pro 11吋 (2024)": ["iPad Pro M4", "iPad Pro 11", "iPad Pro 2024"],
    "iPad Pro 13吋 (2024)": ["iPad Pro M4", "iPad Pro 13", "iPad Pro 2024"],
    
    # AirPods aliases - retailers use various generation naming conventions
    "AirPods Pro 2": ["AirPods Pro 2", "AirPods Pro (第2代)", "AirPods Pro USB-C"],
    "AirPods Pro 3": ["AirPods Pro 3", "AirPods Pro (第3代)"],
    "AirPods 4": ["AirPods 4", "AirPods (第4代)"],

    # Watch aliases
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


def validate_price(price: int, official_price: int, threshold: float = 2.0, min_threshold: float = 0.7) -> bool:
    """
    Validate if scraped price is reasonable.
    - Too high (> threshold * official_price) -> False
    - Too low (< min_threshold * official_price) -> False (Likely an accessory)
    """
    if not price or not official_price:
        return False
        
    if price <= 0:
        return False
        
    # Plan A: Check price floor (Min 70% of official price)
    if price < official_price * min_threshold:
        logger.warning(f"Price {price} is too low compared to official price {official_price} (under {min_threshold*100}%). Suspected accessory.")
        return False
        
    # Check price ceiling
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

    # AirPods variant names are not searchable terms — omit from query
    if capacity in ["標準", "主動降噪款"]:
        return ""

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
    - Normalizes model name by removing bracketed content (e.g., "(2025)", "(M3)") 
      for search but keeps core identifiers.
    - All core words in model must appear in title.
    - Special rule for iPad: Ignores generation numbers like '7' in 'iPad Air 7' 
      as they are rarely in titles.
    - No extra suffix words (Pro, Max, Plus, Ultra, Mini, Air) unless specified in model.
    """
    if not title or not model:
        return False

    title_lower = title.lower()
    
    # 1. Normalize model name: Remove bracketed content for matching
    # Example: "iPad Air 7 (M3) 11吋" -> "iPad Air 7 11吋"
    clean_model = re.sub(r'\(.*?\)', '', model).strip()
    
    # 2. Special rule for iPad: Ignore standalone generation numbers (e.g., Air 7 -> Air)
    # This prevents matching failure when a title says "iPad Air M3" but DB says "iPad Air 7"
    if "ipad" in clean_model.lower():
        clean_model = re.sub(r'\b(7|8|9|10|11)\b', '', clean_model, flags=re.IGNORECASE).strip()
    
    # Replace multiple spaces with single space
    clean_model = re.sub(r'\s+', ' ', clean_model)
    
    model_lower = clean_model.lower()

    # Normalize "wi-fi" to "wifi" for consistency
    title_lower = title_lower.replace("wi-fi", "wifi")
    model_lower = model_lower.replace("wi-fi", "wifi")

    # Get model words
    model_words = model_lower.split()

    # Check all model words are in title
    if not all(word in title_lower for word in model_words):
        logger.debug(f"Model mismatch: word from '{model_lower}' missing in title '{title_lower}'")
        return False

    # AirPods generation number check: for "AirPods Pro 2" / "AirPods Pro 3",
    # require the generation digit to appear after "airpods" in the title.
    # NOTE: \b doesn't work here because Python's re treats Chinese chars as \w,
    # so we use (?<!\d)N(?!\d) to match the digit not adjacent to other digits.
    if "airpods" in model_lower:
        gen_match = re.search(r'(\d+)', model)  # e.g., "2" from "AirPods Pro 2"
        if gen_match:
            n = gen_match.group(1)
            # Require: generation number appears within 30 chars AFTER "airpods"
            # Allows "AirPods Pro 2", "AirPods Pro (第2代) USB-C" etc.
            # Rejects titles where N appears only before "airpods"
            if not re.search(rf'airpods.{{0,30}}(?<!\d){re.escape(n)}(?!\d)', title_lower):
                logger.debug(f"AirPods generation mismatch: '{n}' not found after 'airpods' in '{title_lower}'")
                return False

    # 3. Suffix Validation (Pro/Max/Plus/Ultra/Mini/Air/FE)
    # Check if title contains a suffix that IS NOT in the original model
    original_model_lower = model.lower()
    model_suffixes = set(s for s in MODEL_SUFFIXES if s in original_model_lower)

    for suffix in MODEL_SUFFIXES:
        # Skip if this suffix is part of the original model
        if suffix in model_suffixes:
            continue

        # If suffix appears in title but NOT in original model, it's a different model
        # Use (?<![a-zA-Z])...(?![a-zA-Z]) instead of \b because Python treats
        # CJK characters as \w, so \b fails between ASCII and Chinese (e.g. "Pro第3代")
        if re.search(rf'(?<![a-zA-Z]){suffix}(?![a-zA-Z])', title_lower):
            logger.debug(f"Model mismatch: title '{title}' has extra suffix '{suffix}' not in model '{model}'")
            return False

    # 4. Connectivity suffixes (GPS/LTE/WiFi) - must match exactly if specified in original model
    model_connectivity = [s for s in CONNECTIVITY_SUFFIXES if s in original_model_lower]
    if model_connectivity:
        for conn in model_connectivity:
            if conn not in title_lower:
                logger.debug(f"Model mismatch: title '{title}' missing connectivity '{conn}' from model '{model}'")
                return False

    # 5. Plan C: Check for accessory words immediately following the model name
    # Example: "AirPods Pro 2 保護殼" -> Model name is "AirPods Pro 2", immediately followed by "保護殼"
    escaped_model = re.escape(model_lower)
    # Check if any common accessory word follows the model name with only optional spaces/punctuation
    accessory_follow_pattern = rf'{escaped_model}[\s\W]*(保護|殼|套|矽膠|耳塞|掛勾|防丟|清潔|替換|單耳|海綿)'
    if re.search(accessory_follow_pattern, title_lower):
        logger.debug(f"Model match rejected: model name '{model}' is followed by an accessory term in '{title}'")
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

    # AirPods variant discrimination: "標準" vs "主動降噪款"
    ANC_KEYWORDS = ["降噪", "anc", "noise cancell"]
    title_lower_check = title.lower()
    if capacity == "主動降噪款":
        return any(kw in title_lower_check for kw in ANC_KEYWORDS)
    elif capacity == "標準":
        return not any(kw in title_lower_check for kw in ANC_KEYWORDS)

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


def validate_ipad_brand_match(title: str, model: str) -> bool:
    """
    Validate if a SOGI brand page title matches an iPad model.

    iPad brand page titles may omit screen size (e.g., "iPad Air M3" without "11吋"),
    so we match flexibly:
    - Core product line (iPad, iPad Air, iPad Pro) must appear in title
    - Chip info (M3, M4, A16) is checked if present in both title and model
    - Screen size: if title contains a size, it must match model's size;
      if title has no size, still passes
    - Suffix validation prevents "iPad Air" from matching "iPad Pro"

    Args:
        title: SOGI brand page product title
        model: DB model name (e.g., "iPad Air 7 (M3) 11吋")

    Returns:
        True if title matches the iPad model
    """
    if not title or not model:
        return False

    title_lower = title.lower()
    model_lower = model.lower()

    # 1. Extract core iPad product line from model
    # Order matters: check longer names first
    ipad_lines = ["ipad pro", "ipad air", "ipad mini", "ipad"]
    core_line = None
    for line in ipad_lines:
        if line in model_lower:
            core_line = line
            break

    if not core_line or core_line not in title_lower:
        return False

    # 2. Suffix validation: prevent "iPad Air" matching "iPad Pro" etc.
    for suffix in MODEL_SUFFIXES:
        if suffix in core_line:
            continue  # This suffix is part of the core line (e.g., "air" in "ipad air")
        if re.search(rf'(?<![a-zA-Z]){suffix}(?![a-zA-Z])', title_lower):
            logger.debug(f"iPad brand mismatch: title '{title}' has extra suffix '{suffix}' not in model '{model}'")
            return False

    # 3. Extract and check chip info from bracketed content
    chip_match = re.search(r'\((.*?)\)', model)
    if chip_match:
        chip = chip_match.group(1).lower()  # e.g., "m3", "m4"
        # If title contains ANY chip identifier, verify it matches
        if re.search(r'\b(m[0-9]+|a[0-9]+)\b', title_lower):
            if chip not in title_lower:
                logger.debug(f"iPad brand mismatch: chip '{chip}' not in title '{title}'")
                return False

    # 4. Screen size: flexible matching
    # Extract size from model (e.g., "11吋", "13吋", "10.9吋")
    model_size_match = re.search(r'(\d+\.?\d*)吋', model)
    if model_size_match:
        model_size = model_size_match.group(1)  # e.g., "11", "13", "10.9"
        # Check if title contains ANY size info
        title_size_match = re.search(r'(\d+\.?\d*)吋', title)
        if title_size_match:
            # Title has size → must match model's size
            title_size = title_size_match.group(1)
            if model_size != title_size:
                logger.debug(f"iPad brand mismatch: size {model_size}吋 != title size {title_size}吋")
                return False
        # If title has no 吋 size info, pass through (SOGI might omit it)

    # 5. Filter accessories and refurbished (delegated to caller)
    logger.debug(f"iPad brand match: title '{title}' matches model '{model}'")
    return True


def validate_watch_brand_match(title: str, model: str) -> bool:
    """
    Validate if a SOGI brand page title matches an Apple Watch model.

    Watch brand page titles may omit physical size (e.g., "Apple Watch Series 11"
    without "46mm"), so we match the series name and connectivity only.

    Args:
        title: SOGI brand page product title
        model: DB model name (e.g., "Series 11 Wi-Fi", "SE3 GPS", "Ultra 3 LTE")

    Returns:
        True if title matches the Watch model
    """
    if not title or not model:
        return False

    title_lower = title.lower().replace("wi-fi", "wifi")
    model_lower = model.lower().replace("wi-fi", "wifi")

    # 1. Extract Watch series identifier from model
    # Patterns: "Series 11", "SE3", "Ultra 3"
    series_patterns = [
        (r'(series\s*\d+)', "series"),      # "Series 11"
        (r'(se\s*\d+)', "se"),              # "SE3"
        (r'(ultra\s*\d+)', "ultra"),        # "Ultra 3"
    ]

    series_id = None
    series_type = None
    for pattern, stype in series_patterns:
        m = re.search(pattern, model_lower)
        if m:
            series_id = m.group(1)
            series_type = stype
            break

    if not series_id:
        logger.debug(f"Watch brand mismatch: cannot extract series from model '{model}'")
        return False

    # Normalize spaces for matching: "se 3" == "se3"
    series_id_no_space = series_id.replace(" ", "")
    title_no_space = title_lower.replace(" ", "")

    if series_id_no_space not in title_no_space:
        logger.debug(f"Watch brand mismatch: series '{series_id}' not in title '{title}'")
        return False

    # 2. Suffix validation: prevent "Ultra" matching non-Ultra, "SE" matching non-SE
    for suffix in MODEL_SUFFIXES:
        if suffix in series_id:
            continue  # This suffix is part of the series name
        if re.search(rf'(?<![a-zA-Z]){suffix}(?![a-zA-Z])', title_lower):
            logger.debug(f"Watch brand mismatch: title '{title}' has extra suffix '{suffix}'")
            return False

    # 3. Connectivity: if model specifies GPS/LTE/WiFi, check consistency
    # Only enforce if title ALSO mentions connectivity
    model_conn = [s for s in CONNECTIVITY_SUFFIXES if s in model_lower]
    title_has_conn = any(s in title_lower for s in CONNECTIVITY_SUFFIXES)

    if model_conn and title_has_conn:
        for conn in model_conn:
            if conn not in title_lower:
                logger.debug(f"Watch brand mismatch: connectivity '{conn}' not in title '{title}'")
                return False

    # 4. Do NOT check physical size (46mm, 42mm) — deferred to detail page
    logger.debug(f"Watch brand match: title '{title}' matches model '{model}'")
    return True


def is_accessory_product(title: str, model: str, price: Optional[int] = None, official_price: Optional[int] = None) -> bool:
    """
    Check if product is an accessory (case, screen protector, etc.) rather than the main product.

    Args:
        title: Product title
        model: Expected product model (e.g., "iPhone 17 Pro")
        price: Current price of the product
        official_price: Official price from DB

    Returns:
        True if product is an accessory, False if it's the main product
    """
    if not title:
        return False

    title_lower = title.lower()

    # Plan A: Price-based protection
    # If price is high enough (>= 80% of official price), it's likely a bundle/deal, not just an accessory.
    if price and official_price and price >= (official_price * 0.8):
        # Even if it looks like an accessory by title, the high price suggests it's the main product.
        # We still perform a quick check for very specific "only-accessory" terms.
        strict_accessory_terms = ["單賣", "只有", "僅含", "不含主機", "不含耳機"]
        if any(term in title_lower for term in strict_accessory_terms):
            logger.debug(f"Accessory detected (Strict): title '{title}' contains strict exclusion term")
            return True
        return False

    # Plan B: Expanded accessory keywords
    accessory_keywords = [
        # Chinese accessory names
        "手機殼", "保護殼", "保護套", "皮套", "背蓋",
        "保護貼", "玻璃貼", "螢幕貼", "鋼化膜",
        "充電線", "傳輸線", "充電器", "充電頭", "豆腐頭",
        "耳機套", "收納包", "收納盒",
        "支架", "手機架", "車架",
        "行動電源", "背夾電池",
        "鍵盤", "觸控筆", "筆套",
        "貼紙", "裝飾",
        # AirPods specific accessories
        "耳塞", "替換", "單耳", "防丟", "矽膠", "掛勾", "清潔", "海綿",
        "充電盒", "充電殼", "防塵塞",  # AirPods charging case / dust plugs
        "[加購]", "[配件]", 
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

    # Plan C: AirPods-specific checks
    if "airpods" in model.lower():
        # "適用" (designed for) is a universal signal that this product TARGETS AirPods,
        # meaning it's an accessory, not AirPods itself.
        if "適用" in title_lower:
            logger.debug(f"AirPods accessory: '適用' in title '{title}'")
            return True
        # "通用" (universal/compatible) means it works across generations → always accessory
        if "通用" in title_lower:
            logger.debug(f"AirPods accessory: '通用' in title '{title}'")
            return True
        # Long title with compatibility words
        if len(title) > 45:
            suspicious_words = ["適用於", "相容", "專用", "配件"]
            if any(w in title_lower for w in suspicious_words):
                logger.debug(f"AirPods match rejected: Title too long and contains suspicious words: '{title}'")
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
    Get all possible search terms for a product, including aliases and a cleaned primary term.
    """
    search_terms = []
    
    # 1. Cleaned version of the primary model (Highest Priority for search success)
    # Removes (2025), (M3), and iPad generation numbers like 7, 11
    clean_primary = re.sub(r'\(.*?\)', '', model).strip()
    if "ipad" in clean_primary.lower():
        clean_primary = re.sub(r'\b(7|8|9|10|11)\b', '', clean_primary, flags=re.IGNORECASE).strip()
    clean_primary = re.sub(r'\s+', ' ', clean_primary)
    
    if clean_primary and clean_primary != model:
        search_terms.append(clean_primary)

    # 2. Add original model
    if model not in search_terms:
        search_terms.append(model)

    # 3. Add defined aliases
    if model in PRODUCT_ALIASES:
        for alias in PRODUCT_ALIASES[model]:
            if alias not in search_terms:
                search_terms.append(alias)

    return search_terms
