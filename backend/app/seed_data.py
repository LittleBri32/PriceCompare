"""
Database seeding script for PriceComparer
Run this script to initialize the database with retailers and products
"""

import sys
import os

# Add parent directory to path so we can import from app
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import asyncio
from sqlalchemy.orm import Session
from app.database import SessionLocal, init_db
from app.models import Product, Retailer
from loguru import logger


def seed_retailers(db: Session):
    """Add retailers to the database"""
    retailers_data = [
        {
            "name": "MOMO",
            "url": "https://www.momoshop.com.tw",
            "active": True
        },
        {
            "name": "PChome",
            "url": "https://24h.pchome.com.tw",
            "active": True
        },
        {
            "name": "Coupang",
            "url": "https://www.coupang.com.tw",
            "active": True
        },
        {
            "name": "SOGI",
            "url": "https://www.sogi.com.tw",
            "active": True
        }
    ]

    logger.info("Seeding retailers...")
    for retailer_data in retailers_data:
        # Check if retailer already exists
        existing = db.query(Retailer).filter(Retailer.name == retailer_data["name"]).first()
        if existing:
            logger.info(f"Retailer {retailer_data['name']} already exists, skipping...")
            continue

        retailer = Retailer(**retailer_data)
        db.add(retailer)
        logger.info(f"Added retailer: {retailer_data['name']}")

    db.commit()
    logger.success("Retailers seeded successfully!")


def seed_products(db: Session):
    """Add all Apple products to the database"""
    products_data = [
        # ===== iPhone 17 系列 =====
        {"category": "iPhone", "model": "iPhone 17", "capacity": "256GB", "official_price": 29900},
        {"category": "iPhone", "model": "iPhone 17", "capacity": "512GB", "official_price": 36900},

        # iPhone 17 Air
        {"category": "iPhone", "model": "iPhone 17 Air", "capacity": "256GB", "official_price": 36900},
        {"category": "iPhone", "model": "iPhone 17 Air", "capacity": "512GB", "official_price": 43900},
        {"category": "iPhone", "model": "iPhone 17 Air", "capacity": "1TB", "official_price": 50900},

        # iPhone 17 Pro
        {"category": "iPhone", "model": "iPhone 17 Pro", "capacity": "256GB", "official_price": 39900},
        {"category": "iPhone", "model": "iPhone 17 Pro", "capacity": "512GB", "official_price": 46900},
        {"category": "iPhone", "model": "iPhone 17 Pro", "capacity": "1TB", "official_price": 53900},

        # iPhone 17 Pro Max
        {"category": "iPhone", "model": "iPhone 17 Pro Max", "capacity": "256GB", "official_price": 44900},
        {"category": "iPhone", "model": "iPhone 17 Pro Max", "capacity": "512GB", "official_price": 51900},
        {"category": "iPhone", "model": "iPhone 17 Pro Max", "capacity": "1TB", "official_price": 58900},
        {"category": "iPhone", "model": "iPhone 17 Pro Max", "capacity": "2TB", "official_price": 72900},

        # ===== iPad 系列 =====
        # iPad 11 11吋 (2025)
        {"category": "iPad", "model": "iPad 11 11吋 (2025)", "capacity": "128GB", "official_price": 10900},
        {"category": "iPad", "model": "iPad 11 11吋 (2025)", "capacity": "256GB", "official_price": 19900},
        {"category": "iPad", "model": "iPad 11 11吋 (2025)", "capacity": "512GB", "official_price": 21400},

        # iPad 10 10.9吋 (2022)
        {"category": "iPad", "model": "iPad 10 10.9吋 (2022)", "capacity": "64GB", "official_price": 10290},
        {"category": "iPad", "model": "iPad 10 10.9吋 (2022)", "capacity": "256GB", "official_price": 14900},

        # iPad Air 7 (M3) 11吋
        {"category": "iPad", "model": "iPad Air 7 (M3) 11吋", "capacity": "128GB", "official_price": 19900},
        {"category": "iPad", "model": "iPad Air 7 (M3) 11吋", "capacity": "256GB", "official_price": 23400},
        {"category": "iPad", "model": "iPad Air 7 (M3) 11吋", "capacity": "512GB", "official_price": 30400},
        {"category": "iPad", "model": "iPad Air 7 (M3) 11吋", "capacity": "1TB", "official_price": 37400},

        # iPad Air 7 (M3) 13吋
        {"category": "iPad", "model": "iPad Air 7 (M3) 13吋", "capacity": "128GB", "official_price": 26900},
        {"category": "iPad", "model": "iPad Air 7 (M3) 13吋", "capacity": "256GB", "official_price": 30400},
        {"category": "iPad", "model": "iPad Air 7 (M3) 13吋", "capacity": "512GB", "official_price": 37400},
        {"category": "iPad", "model": "iPad Air 7 (M3) 13吋", "capacity": "1TB", "official_price": 44000},

        # iPad Pro 13吋 (2024)
        {"category": "iPad", "model": "iPad Pro 13吋 (2024)", "capacity": "256GB", "official_price": 45900},
        {"category": "iPad", "model": "iPad Pro 13吋 (2024)", "capacity": "512GB", "official_price": 52900},
        {"category": "iPad", "model": "iPad Pro 13吋 (2024)", "capacity": "1TB", "official_price": 66900},
        {"category": "iPad", "model": "iPad Pro 13吋 (2024)", "capacity": "2TB", "official_price": 80900},

        # iPad Pro 11吋 (2024)
        {"category": "iPad", "model": "iPad Pro 11吋 (2024)", "capacity": "256GB", "official_price": 34900},
        {"category": "iPad", "model": "iPad Pro 11吋 (2024)", "capacity": "512GB", "official_price": 41900},
        {"category": "iPad", "model": "iPad Pro 11吋 (2024)", "capacity": "1TB", "official_price": 55900},
        {"category": "iPad", "model": "iPad Pro 11吋 (2024)", "capacity": "2TB", "official_price": 69900},

        # ===== AirPods 系列 =====
        {"category": "AirPods", "model": "AirPods Pro 3", "capacity": "標準", "official_price": 7490},
        {"category": "AirPods", "model": "AirPods Pro 2", "capacity": "標準", "official_price": 7490},
        {"category": "AirPods", "model": "AirPods 4", "capacity": "標準", "official_price": 4490},
        {"category": "AirPods", "model": "AirPods 4", "capacity": "主動降噪款", "official_price": 5990},

        # ===== Apple Watch 系列 =====
        {"category": "Watch", "model": "Series 11 Wi-Fi", "capacity": "46mm", "official_price": 13900},
        {"category": "Watch", "model": "Series 11 Wi-Fi", "capacity": "42mm", "official_price": 12900},
        {"category": "Watch", "model": "SE3 GPS", "capacity": "44mm", "official_price": 8900},
        {"category": "Watch", "model": "SE3 GPS", "capacity": "40mm", "official_price": 7900},
        {"category": "Watch", "model": "Ultra 3 LTE", "capacity": "49mm", "official_price": 26900},
    ]

    logger.info("Seeding products...")
    added_count = 0
    skipped_count = 0

    for product_data in products_data:
        # Check if product already exists
        existing = db.query(Product).filter(
            Product.category == product_data["category"],
            Product.model == product_data["model"],
            Product.capacity == product_data["capacity"]
        ).first()

        if existing:
            logger.debug(f"Product {product_data['model']} {product_data['capacity']} already exists, skipping...")
            skipped_count += 1
            continue

        product = Product(**product_data)
        db.add(product)
        logger.info(f"Added product: {product_data['category']} - {product_data['model']} {product_data['capacity']} - NT${product_data['official_price']:,}")
        added_count += 1

    db.commit()
    logger.success(f"Products seeded successfully! Added: {added_count}, Skipped: {skipped_count}")


def main():
    """Main seeding function"""
    logger.info("Starting database seeding...")

    # Initialize database tables
    logger.info("Initializing database tables...")
    init_db()

    # Create database session
    db = SessionLocal()

    try:
        # Seed retailers
        seed_retailers(db)

        # Seed products
        seed_products(db)

        logger.success("Database seeding completed successfully!")

        # Print summary
        retailer_count = db.query(Retailer).count()
        product_count = db.query(Product).count()

        # Count by category
        iphone_count = db.query(Product).filter(Product.category == "iPhone").count()
        ipad_count = db.query(Product).filter(Product.category == "iPad").count()
        airpods_count = db.query(Product).filter(Product.category == "AirPods").count()
        watch_count = db.query(Product).filter(Product.category == "Watch").count()

        logger.info(f"\n{'='*60}")
        logger.info("Database Summary:")
        logger.info(f"{'='*60}")
        logger.info(f"Total retailers: {retailer_count}")
        logger.info(f"Total products: {product_count}")
        logger.info(f"  - iPhone: {iphone_count}")
        logger.info(f"  - iPad: {ipad_count}")
        logger.info(f"  - AirPods: {airpods_count}")
        logger.info(f"  - Watch: {watch_count}")
        logger.info(f"{'='*60}")

    except Exception as e:
        logger.error(f"Error during seeding: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
