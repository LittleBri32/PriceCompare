import os
import json
import redis
import time
import asyncio
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import Product, Retailer, Price
# Import specific scrapers
# Note: These imports assume the files exist in app/scrapers/
# We need to make sure the scraper classes are importable
from app.scrapers.momo import MOMOScraper
from app.scrapers.pchome import PChomeScraper
from app.scrapers.coupang import CoupangScraper
from app.scrapers.sogi import SOGIScraper
from app.utils.helpers import validate_price
from loguru import logger

# Redis connection
redis_host = os.getenv("REDIS_HOST", "localhost")
redis_port = os.getenv("REDIS_PORT", "6379")
r = redis.Redis(host=redis_host, port=redis_port, db=0)

# Map retailer names to scraper classes
SCRAPER_MAP = {
    "MOMO": MOMOScraper,
    "PChome": PChomeScraper,
    "Coupang": CoupangScraper,
    "SOGI": SOGIScraper
}

async def scrape_product_task(product_id: int, retailer_ids: list = None):
    """
    Async task to scrape a single product across active retailers.
    If retailer_ids is provided, only scrape those retailers.
    """
    db = SessionLocal()
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            logger.error(f"Product ID {product_id} not found in database.")
            return

        retailer_query = db.query(Retailer).filter(Retailer.active == True)
        if retailer_ids:
            retailer_query = retailer_query.filter(Retailer.id.in_(retailer_ids))
        retailers = retailer_query.all()
        logger.info(f"Starting scrape task for: {product.model} ({product.capacity}) with {len(retailers)} retailers")

        for retailer in retailers:
            if retailer.name == "SOGI":
                model_lower = product.model.lower()
                if not any(kw in model_lower for kw in ["iphone", "ipad", "airpods", "series", "se3", "ultra"]):
                    logger.debug(f"SOGI: skipping non-Apple product {product.model}")
                    continue

            scraper_cls = SCRAPER_MAP.get(retailer.name)
            if not scraper_cls:
                logger.warning(f"No scraper found for retailer: {retailer.name}")
                continue
            
            scraper = scraper_cls()
            try:
                # Initialize browser
                await scraper.init_browser()
                
                # Perform scraping
                # Note: Some scrapers might have slightly different signatures, 
                # but base.py defines scrape_product(model, capacity)
                result = await scraper.scrape_product(product.model, product.capacity, product.official_price or 0)
                
                if result and result.get("price"):
                    # Plan A: Validate price before saving
                    if not validate_price(result["price"], product.official_price):
                        logger.warning(f"❌ Skipping {product.model} on {retailer.name}: Price {result['price']} failed validation (likely accessory)")
                        continue

                    logger.info(f"✅ Found price for {product.model} on {retailer.name}: {result['price']}")
                    
                    # Create Price record
                    price_record = Price(
                        product_id=product.id,
                        retailer_id=retailer.id,
                        price=result["price"],
                        stock_status=result.get("stock_status", "Unknown"),
                        product_url=result.get("product_url"),
                        has_coupon=result.get("has_coupon", False),
                        cashback_note=result.get("cashback_note"),
                        includes_accessories=result.get("includes_accessories", False)
                    )
                    db.add(price_record)
                    db.commit()
                else:
                    logger.warning(f"❌ No price found for {product.model} on {retailer.name}")
                    
            except Exception as e:
                logger.error(f"⚠️ Error scraping {product.model} on {retailer.name}: {e}")
                db.rollback()
            finally:
                # Ensure browser is closed
                if hasattr(scraper, 'close_browser'):
                    await scraper.close_browser()
                    
    except Exception as e:
        logger.error(f"Task failed for product {product_id}: {e}")
    finally:
        db.close()

def run_worker():
    logger.info("🚀 Starting Python Scraper Worker...")
    logger.info(f"📡 Listening on Redis queue: scrape_queue (Host: {redis_host})")
    
    while True:
        try:
            # BRPOP: Blocking pop from right. Timeout 5s to allow loop to check for exit signals (if any)
            result = r.brpop("scrape_queue", timeout=5)
            
            if result:
                # result is a tuple (b'scrape_queue', b'{"product_id": 1, ...}')
                queue_name, data = result
                try:
                    task = json.loads(data)
                    product_id = task.get("product_id")
                    
                    if product_id:
                        retailer_ids = task.get("retailer_ids")
                        logger.info(f"📥 Received task for Product ID: {product_id}, Retailers: {retailer_ids or 'all'}")
                        asyncio.run(scrape_product_task(product_id, retailer_ids=retailer_ids))
                    else:
                        logger.warning("Received invalid task format (missing product_id)")
                        
                except json.JSONDecodeError:
                    logger.error(f"Failed to decode task JSON: {data}")
                except Exception as e:
                    logger.error(f"Error processing task: {e}")
            
            # Small sleep to prevent tight loop CPU usage if brpop returns immediately (rare)
            # time.sleep(0.1) 
                    
        except redis.exceptions.ConnectionError:
            logger.error("Redis connection lost. Retrying in 5s...")
            time.sleep(5)
        except Exception as e:
            logger.error(f"Worker main loop error: {e}")
            time.sleep(1)

if __name__ == "__main__":
    run_worker()
