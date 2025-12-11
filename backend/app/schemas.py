from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, Dict, List
from datetime import datetime, date


# Product Schemas
class ProductBase(BaseModel):
    category: str = Field(..., example="iPhone")
    model: str = Field(..., example="iPhone 17")
    capacity: str = Field(..., example="256GB")
    official_price: int = Field(..., example=29900)


class ProductCreate(ProductBase):
    pass


class Product(ProductBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Retailer Schemas
class RetailerBase(BaseModel):
    name: str = Field(..., example="MOMO")
    url: Optional[str] = Field(None, example="https://www.momoshop.com.tw")
    active: bool = True


class RetailerCreate(RetailerBase):
    pass


class Retailer(RetailerBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


# Price Schemas
class PriceBase(BaseModel):
    product_id: int
    retailer_id: int
    price: int = Field(..., example=29800)
    stock_status: Optional[str] = Field(None, example="現貨")
    product_url: Optional[str] = Field(None, example="https://example.com/product")
    has_coupon: bool = False
    cashback_note: Optional[str] = None
    includes_accessories: bool = False


class PriceCreate(PriceBase):
    pass


class Price(PriceBase):
    id: int
    scraped_at: datetime

    class Config:
        from_attributes = True


# Extended Price with Product and Retailer info
class PriceWithDetails(Price):
    product: Product
    retailer: Retailer


# Price Comparison Schemas
class RetailerPrice(BaseModel):
    retailer_name: str
    price: int
    stock_status: Optional[str]
    product_url: Optional[str]
    has_coupon: bool = False
    cashback_note: Optional[str] = None
    includes_accessories: bool = False
    scraped_at: datetime


class ProductPriceComparison(BaseModel):
    product: Product
    prices: List[RetailerPrice]
    lowest_price: Optional[int] = None
    lowest_retailer: Optional[str] = None


class DatePriceComparison(BaseModel):
    date: date
    products: List[ProductPriceComparison]


# Price Change Report Schemas
class PriceChange(BaseModel):
    product: Product
    retailer_name: str
    current_price: int
    previous_price: Optional[int]
    price_change: Optional[int] = None  # Difference in price
    price_change_ratio: Optional[float] = None  # Change relative to official price
    status: str = "價平"  # 價平, 上升, 下降
    official_price: int


class PriceChangeReport(BaseModel):
    date: date
    previous_date: Optional[date]
    changes: List[PriceChange]


# Scraping Request/Response
class ScrapeRequest(BaseModel):
    product_ids: Optional[List[int]] = None  # If None, scrape all products
    retailer_ids: Optional[List[int]] = None  # If None, scrape all retailers


class ScrapeResult(BaseModel):
    success: bool
    message: str
    products_scraped: int
    retailers_scraped: int
    prices_collected: int
    errors: List[str] = []


# API Response wrapper
class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict] = None
