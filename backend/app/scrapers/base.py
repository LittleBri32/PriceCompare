from abc import ABC, abstractmethod
from typing import Optional, Dict
import time
import asyncio
from playwright.async_api import async_playwright, Browser, Page
from loguru import logger
from ..config import get_settings
from ..utils.helpers import parse_price, detect_stock_status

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

    async def fetch_page(self, url: str, wait_for: Optional[str] = None) -> str:
        """
        Fetch page content using Playwright.

        Args:
            url: URL to fetch
            wait_for: CSS selector to wait for before returning content

        Returns:
            Page HTML content
        """
        try:
            if not self.page:
                await self.init_browser()

            logger.info(f"Fetching {url}")
            await self.page.goto(url, wait_until="domcontentloaded", timeout=30000)

            # Wait for specific element if provided
            if wait_for:
                await self.page.wait_for_selector(wait_for, timeout=10000)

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
    async def scrape_product(self, model: str, capacity: str) -> Dict:
        """
        Scrape product information for given model and capacity.

        Args:
            model: Product model (e.g., "iPhone 17")
            capacity: Storage capacity (e.g., "256GB")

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
