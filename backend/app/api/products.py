from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from loguru import logger

from ..database import get_db
from ..models import Product as ProductModel
from ..schemas import Product, ProductCreate, APIResponse

router = APIRouter()


@router.get("/", response_model=List[Product])
def get_products(
    skip: int = 0,
    limit: int = 100,
    category: str = None,
    model: str = None,
    db: Session = Depends(get_db)
):
    """
    Get list of all products with optional filtering.

    - **skip**: Number of records to skip (pagination)
    - **limit**: Maximum number of records to return
    - **category**: Filter by category (e.g., 'iPhone')
    - **model**: Filter by model (e.g., 'iPhone 17')
    """
    query = db.query(ProductModel)

    if category:
        query = query.filter(ProductModel.category == category)
    if model:
        query = query.filter(ProductModel.model == model)

    products = query.offset(skip).limit(limit).all()
    return products


@router.get("/{product_id}", response_model=Product)
def get_product(product_id: int, db: Session = Depends(get_db)):
    """Get a specific product by ID"""
    product = db.query(ProductModel).filter(ProductModel.id == product_id).first()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found"
        )

    return product


@router.post("/", response_model=Product, status_code=status.HTTP_201_CREATED)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    """
    Create a new product.

    This endpoint allows adding new iPhone models to the system.
    """
    # Check if product already exists
    existing = db.query(ProductModel).filter(
        ProductModel.category == product.category,
        ProductModel.model == product.model,
        ProductModel.capacity == product.capacity
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Product {product.model} {product.capacity} already exists"
        )

    # Create new product
    db_product = ProductModel(**product.model_dump())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)

    logger.info(f"Created product: {db_product.model} {db_product.capacity}")

    return db_product


@router.delete("/{product_id}", response_model=APIResponse)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    """Delete a product by ID"""
    product = db.query(ProductModel).filter(ProductModel.id == product_id).first()

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found"
        )

    db.delete(product)
    db.commit()

    logger.info(f"Deleted product: {product.model} {product.capacity}")

    return APIResponse(
        success=True,
        message=f"Product {product.model} {product.capacity} deleted successfully"
    )
