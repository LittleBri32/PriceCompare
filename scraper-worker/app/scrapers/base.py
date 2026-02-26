from abc import ABC, abstractmethod
from typing import Optional, Dict, List
import time
import asyncio
from playwright.async_api import async_playwright, Browser, Page
from loguru import logger
from ..config import get_settings
from ..utils.helpers import parse_price, detect_stock_status, get_product_search_terms

settings = get_settings()


class BaseScraper(ABC):
    """Base class for all retailer scrapers"""

    def __init__(self, retailer_name: str):
        self.retailer_name = retailer_name
        self.delay = settings.SCRAPING_DELAY
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None

    async def __aenter__(self):
        """Async context manager entry"""
        await self.init_browser()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close_browser()

    async def init_browser(self):
        """Initialize Playwright browser"""
        try:
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(headless=True)
            self.page = await self.browser.new_page()
            logger.info(f"Browser initialized for {self.retailer_name}")
        except Exception as e:
            logger.error(f"Failed to initialize browser for {self.retailer_name}: {e}")
            raise

    async def close_browser(self):
        """Close Playwright browser"""
        if self.browser:
            await self.browser.close()
            logger.info(f"Browser closed for {self.retailer_name}")

    async def fetch_page(self, url: str, wait_for: Optional[str] = None, timeout: int = 30000) -> str:
        """
        Fetch page content using Playwright.

        Args:
            url: URL to fetch
            wait_for: CSS selector to wait for before returning content
            timeout: Timeout in milliseconds (default: 30000)

        Returns:
            Page HTML content
        """
        try:
            if not self.page:
                await self.init_browser()

            logger.info(f"Fetching {url}")
            await self.page.goto(url, wait_until="domcontentloaded", timeout=timeout)

            # Wait for specific element if provided
            if wait_for:
                await self.page.wait_for_selector(wait_for, timeout=timeout)

            # Add small delay to ensure dynamic content loads
            await asyncio.sleep(1)

            content = await self.page.content()
            logger.debug(f"Successfully fetched {url}")

            # Respect rate limiting
            await asyncio.sleep(self.delay)

            return content

        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            raise

    @abstractmethod
    async def scrape_product(self, model: str, capacity: str, official_price: int = 0) -> Dict:
        """
        Scrape product information for given model and capacity.

        Args:
            model: Product model (e.g., "iPhone 17")
            capacity: Storage capacity (e.g., "256GB")
            official_price: Official retail price; candidates with price > official_price are skipped

        Returns:
            Dictionary containing:
            {
                "price": int,
                "stock_status": str,
                "product_url": str,
                "has_coupon": bool,  # MOMO only
                "cashback_note": str,  # Coupang only
                "includes_accessories": bool
            }
        """
        raise NotImplementedError

    @abstractmethod
    def build_search_url(self, model: str, capacity: str) -> str:
        """
        Build search URL for the retailer.

        Args:
            model: Product model
            capacity: Storage capacity

        Returns:
            Search URL string
        """
        raise NotImplementedError

    def parse_price(self, price_str: str) -> Optional[int]:
        """Parse price string to integer"""
        return parse_price(price_str)

    def detect_stock_status(self, html_text: str) -> str:
        """Detect stock status from HTML"""
        return detect_stock_status(html_text)

    def get_search_terms(self, model: str) -> List[str]:
        """
        Get all possible search terms for a product model, including aliases.

        Args:
            model: Product model name

        Returns:
            List of search terms to try
        """
        return get_product_search_terms(model)

    async def scrape_product_with_aliases(self, model: str, capacity: str) -> Dict:
        """
        Scrape product with automatic alias fallback.

        This method tries the primary model name first, then falls back to aliases
        if no product is found.

        Args:
            model: Product model name
            capacity: Storage capacity

        Returns:
            Scraping result dictionary
        """
        search_terms = self.get_search_terms(model)
        logger.info(f"Search terms for {model}: {search_terms}")

        for idx, search_term in enumerate(search_terms):
            logger.info(f"Attempting search with term {idx + 1}/{len(search_terms)}: '{search_term}'")

            try:
                result = await self.scrape_product(search_term, capacity)

                # If we found a valid price, return immediately
                if result.get("price") is not None:
                    logger.info(f"Successfully found product with search term: '{search_term}'")
                    return result

                # If out of stock but product exists, keep trying other terms
                # unless this is the last term
                if idx < len(search_terms) - 1:
                    logger.info(f"No price found with '{search_term}', trying next alias...")
                    continue
                else:
                    # Last term and still no price, return the last result
                    logger.warning(f"No valid price found after trying all aliases for {model}")
                    return result

            except Exception as e:
                logger.error(f"Error scraping with term '{search_term}': {e}")
                if idx == len(search_terms) - 1:
                    # Last term failed, re-raise
                    raise
                # Try next term
                continue

        # Should not reach here, but return empty result as fallback
        return {
            "price": None,
            "stock_status": "缺貨",
            "product_url": None,
            "has_coupon": False,
            "cashback_note": None,
            "includes_accessories": False
        }
