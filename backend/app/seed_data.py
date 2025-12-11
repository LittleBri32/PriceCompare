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
    """Add iPhone products to the database"""
    products_data = [
        # iPhone 17
        {"category": "iPhone", "model": "iPhone 17", "capacity": "256GB", "official_price": 29900},
        {"category": "iPhone", "model": "iPhone 17", "capacity": "512GB", "official_price": 36900},

        # iPhone Air
        {"category": "iPhone", "model": "iPhone Air", "capacity": "256GB", "official_price": 36900},
        {"category": "iPhone", "model": "iPhone Air", "capacity": "512GB", "official_price": 43900},
        {"category": "iPhone", "model": "iPhone Air", "capacity": "1TB", "official_price": 50900},

        # iPhone 17 Pro
        {"category": "iPhone", "model": "iPhone 17 Pro", "capacity": "256GB", "official_price": 39900},
        {"category": "iPhone", "model": "iPhone 17 Pro", "capacity": "512GB", "official_price": 46900},
        {"category": "iPhone", "model": "iPhone 17 Pro", "capacity": "1TB", "official_price": 53900},

        # iPhone 17 Pro Max
        {"category": "iPhone", "model": "iPhone 17 Pro Max", "capacity": "256GB", "official_price": 44900},
        {"category": "iPhone", "model": "iPhone 17 Pro Max", "capacity": "512GB", "official_price": 51900},
        {"category": "iPhone", "model": "iPhone 17 Pro Max", "capacity": "1TB", "official_price": 58900},
        {"category": "iPhone", "model": "iPhone 17 Pro Max", "capacity": "2TB", "official_price": 72900},
    ]

    logger.info("Seeding products...")
    for product_data in products_data:
        # Check if product already exists
        existing = db.query(Product).filter(
            Product.category == product_data["category"],
            Product.model == product_data["model"],
            Product.capacity == product_data["capacity"]
        ).first()

        if existing:
            logger.info(f"Product {product_data['model']} {product_data['capacity']} already exists, skipping...")
            continue

        product = Product(**product_data)
        db.add(product)
        logger.info(f"Added product: {product_data['model']} {product_data['capacity']} - NT${product_data['official_price']}")

    db.commit()
    logger.success("Products seeded successfully!")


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
        logger.info(f"Total retailers: {retailer_count}")
        logger.info(f"Total products: {product_count}")

    except Exception as e:
        logger.error(f"Error during seeding: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
