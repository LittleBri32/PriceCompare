from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(50), nullable=False, index=True)
    model = Column(String(100), nullable=False, index=True)
    capacity = Column(String(20), nullable=False)
    official_price = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    prices = relationship("Price", back_populates="product", cascade="all, delete-orphan")

    # Unique constraint
    __table_args__ = (
        UniqueConstraint('category', 'model', 'capacity', name='unique_product'),
        Index('idx_product_lookup', 'category', 'model', 'capacity'),
    )

    def __repr__(self):
        return f"<Product(id={self.id}, model={self.model}, capacity={self.capacity})>"


class Retailer(Base):
    __tablename__ = "retailers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    url = Column(String(255))
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    prices = relationship("Price", back_populates="retailer", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Retailer(id={self.id}, name={self.name})>"


class Price(Base):
    __tablename__ = "prices"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    retailer_id = Column(Integer, ForeignKey("retailers.id", ondelete="CASCADE"), nullable=False)
    price = Column(Integer, nullable=False)
    stock_status = Column(String(20))  # 現貨, 預購, 缺貨
    product_url = Column(String(500))
    has_coupon = Column(Boolean, default=False)  # MOMO coupon availability
    cashback_note = Column(String(255))  # Coupang cashback info
    includes_accessories = Column(Boolean, default=False)
    scraped_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # Relationships
    product = relationship("Product", back_populates="prices")
    retailer = relationship("Retailer", back_populates="prices")

    # Indexes for common queries
    __table_args__ = (
        Index('idx_price_lookup', 'product_id', 'retailer_id', 'scraped_at'),
        Index('idx_price_date', 'scraped_at'),
    )

    def __repr__(self):
        return f"<Price(id={self.id}, product_id={self.product_id}, retailer_id={self.retailer_id}, price={self.price})>"
