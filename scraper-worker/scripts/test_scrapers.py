"""
Test script for web scrapers
Use this to test individual scrapers and adjust CSS selectors
"""

import sys
import os

# Add parent directory to path so we can import from app
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import asyncio
from loguru import logger
from app.scrapers.momo import MOMOScraper
from app.scrapers.pchome import PChomeScraper
from app.scrapers.coupang import CoupangScraper
from app.scrapers.sogi import SOGIScraper


async def test_scraper(scraper_class, scraper_name, model, capacity):
    """Test a single scraper"""
    logger.info(f"\n{'='*60}")
    logger.info(f"Testing {scraper_name} scraper")
    logger.info(f"Product: {model} {capacity}")
    logger.info(f"{'='*60}")

    try:
        async with scraper_class() as scraper:
            result = await scraper.scrape_product(model, capacity)

            logger.info(f"\n{scraper_name} Results:")
            logger.info(f"  Price: {result.get('price', 'N/A')}")
            logger.info(f"  Stock Status: {result.get('stock_status', 'N/A')}")
            logger.info(f"  Product URL: {result.get('product_url', 'N/A')}")
            logger.info(f"  Has Coupon: {result.get('has_coupon', False)}")
            logger.info(f"  Cashback Note: {result.get('cashback_note', 'N/A')}")
            logger.info(f"  Includes Accessories: {result.get('includes_accessories', False)}")

            if result.get('price'):
                logger.success(f"{scraper_name} scraping successful!")
            else:
                logger.warning(f"{scraper_name} found no price")

            return result

    except Exception as e:
        logger.error(f"Error testing {scraper_name} scraper: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_all_scrapers(model="iPhone 17", capacity="256GB"):
    """Test all scrapers with a specific product"""
    logger.info(f"\n{'#'*60}")
    logger.info(f"Testing all scrapers for: {model} {capacity}")
    logger.info(f"{'#'*60}\n")

    scrapers = [
        (MOMOScraper, "MOMO"),
        (PChomeScraper, "PChome"),
        (CoupangScraper, "Coupang"),
        (SOGIScraper, "SOGI"),
    ]

    results = {}
    for scraper_class, scraper_name in scrapers:
        result = await test_scraper(scraper_class, scraper_name, model, capacity)
        results[scraper_name] = result

    # Summary
    logger.info(f"\n{'='*60}")
    logger.info("SUMMARY")
    logger.info(f"{'='*60}")

    successful = [name for name, result in results.items() if result and result.get('price')]
    failed = [name for name, result in results.items() if not result or not result.get('price')]

    logger.info(f"Successful: {len(successful)}/{len(scrapers)}")
    if successful:
        logger.success(f"  ✓ {', '.join(successful)}")
    if failed:
        logger.warning(f"  ✗ {', '.join(failed)}")

    # Price comparison
    prices = {name: result.get('price') for name, result in results.items() if result and result.get('price')}
    if prices:
        logger.info(f"\nPrice Comparison:")
        for name, price in sorted(prices.items(), key=lambda x: x[1] if x[1] else float('inf')):
            logger.info(f"  {name}: NT${price:,}")

        lowest_retailer = min(prices.items(), key=lambda x: x[1])
        logger.success(f"\nLowest Price: {lowest_retailer[0]} - NT${lowest_retailer[1]:,}")


async def test_specific_scraper():
    """Test a specific scraper interactively"""
    print("\n" + "="*60)
    print("Test Specific Scraper")
    print("="*60)

    scrapers = {
        "1": (MOMOScraper, "MOMO"),
        "2": (PChomeScraper, "PChome"),
        "3": (CoupangScraper, "Coupang"),
        "4": (SOGIScraper, "SOGI"),
    }

    print("\nAvailable scrapers:")
    for key, (_, name) in scrapers.items():
        print(f"  {key}. {name}")

    choice = input("\nSelect scraper (1-4): ").strip()
    if choice not in scrapers:
        logger.error("Invalid choice")
        return
        
    scraper_class, scraper_name = scrapers[choice]

    products_to_test = [
        ("iPhone 17", "256GB"),
        ("iPhone 17 Pro", "512GB"),
        ("iPhone 17 Pro Max", "512GB"),
    ]

    print("\nWhich product do you want to test?")
    for i, (model, capacity) in enumerate(products_to_test):
        print(f"  {i+1}. {model} {capacity}")
    print("  c. Custom product")

    product_choice = input(f"\nSelect a product (1-{len(products_to_test)}, or 'c' for custom) [default: 1]: ").strip() or "1"

    model, capacity = None, None

    if product_choice.isdigit() and 1 <= int(product_choice) <= len(products_to_test):
        model, capacity = products_to_test[int(product_choice) - 1]
    elif product_choice.lower() == 'c':
        model = input("Enter model: ").strip()
        capacity = input("Enter capacity: ").strip()
    else:
        logger.error("Invalid product choice")
        return

    if model and capacity:
        await test_scraper(scraper_class, scraper_name, model, capacity)


async def main():
    """Main test function"""
    print("\n" + "#"*60)
    print("PriceComparer - Scraper Testing Tool")
    print("#"*60)

    print("\nOptions:")
    print("  1. Test all scrapers (quick test)")
    print("  2. Test specific scraper")
    print("  3. Custom test (all scrapers with custom product)")

    choice = input("\nSelect option (1-3): ").strip()

    if choice == "1":
        await test_all_scrapers("iPhone 17", "256GB")
    elif choice == "2":
        await test_specific_scraper()
    elif choice == "3":
        model = input("Enter model: ").strip()
        capacity = input("Enter capacity: ").strip()
        await test_all_scrapers(model, capacity)
    else:
        logger.error("Invalid choice")


if __name__ == "__main__":
    asyncio.run(main())
