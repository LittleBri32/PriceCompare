"""
Pytest configuration and shared fixtures
"""
import pytest
from typing import Generator
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from app.main import app
from app.database import get_db, Base
from app.models import Product, Retailer, Price

# Use SQLite in-memory database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db() -> Generator[Session, None, None]:
    """
    Create a fresh database for each test

    Yields:
        Database session for testing
    """
    # Create all tables
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        # Drop all tables after test
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db: Session) -> Generator[TestClient, None, None]:
    """
    Create a test client with overridden database dependency

    Args:
        db: Test database session

    Yields:
        FastAPI test client
    """
    def override_get_db():
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def sample_retailer(db: Session) -> Retailer:
    """
    Create a sample retailer for testing

    Args:
        db: Database session

    Returns:
        Sample retailer instance
    """
    retailer = Retailer(
        name="TestRetailer",
        website_url="https://test.com",
        is_active=True
    )
    db.add(retailer)
    db.commit()
    db.refresh(retailer)
    return retailer


@pytest.fixture
def sample_product(db: Session) -> Product:
    """
    Create a sample product for testing

    Args:
        db: Database session

    Returns:
        Sample product instance
    """
    product = Product(
        category="iPhone",
        model="iPhone 15 Pro",
        capacity="256GB",
        official_price=36900
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@pytest.fixture
def sample_price(db: Session, sample_product: Product, sample_retailer: Retailer) -> Price:
    """
    Create a sample price record for testing

    Args:
        db: Database session
        sample_product: Sample product
        sample_retailer: Sample retailer

    Returns:
        Sample price instance
    """
    price = Price(
        product_id=sample_product.id,
        retailer_id=sample_retailer.id,
        price=35900,
        stock_status="現貨",
        product_url="https://test.com/product/123"
    )
    db.add(price)
    db.commit()
    db.refresh(price)
    return price


@pytest.fixture
def multiple_products(db: Session) -> list[Product]:
    """
    Create multiple products for testing

    Args:
        db: Database session

    Returns:
        List of product instances
    """
    products = [
        Product(category="iPhone", model="iPhone 15 Pro", capacity="256GB", official_price=36900),
        Product(category="iPhone", model="iPhone 15 Pro", capacity="512GB", official_price=42900),
        Product(category="iPad", model="iPad Air 6 (M2) 11吋", capacity="128GB", official_price=19900),
        Product(category="Watch", model="Series 10 Wi-Fi", capacity="42mm", official_price=12900),
        Product(category="AirPods", model="AirPods Pro 2", capacity="主動降噪款", official_price=7490),
    ]

    for product in products:
        db.add(product)

    db.commit()

    for product in products:
        db.refresh(product)

    return products


@pytest.fixture
def multiple_retailers(db: Session) -> list[Retailer]:
    """
    Create multiple retailers for testing

    Args:
        db: Database session

    Returns:
        List of retailer instances
    """
    retailers = [
        Retailer(name="MOMO", website_url="https://momo.com", is_active=True),
        Retailer(name="PChome", website_url="https://pchome.com.tw", is_active=True),
        Retailer(name="Coupang", website_url="https://coupang.tw", is_active=True),
        Retailer(name="SOGI", website_url="https://sogi.com.tw", is_active=True),
    ]

    for retailer in retailers:
        db.add(retailer)

    db.commit()

    for retailer in retailers:
        db.refresh(retailer)

    return retailers
