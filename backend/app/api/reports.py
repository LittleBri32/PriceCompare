from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date
from loguru import logger

from ..database import get_db
from ..schemas import PriceChangeReport, PriceChange
from ..services.price_service import PriceService

router = APIRouter()


@router.get("/price-changes", response_model=PriceChangeReport)
def get_price_changes(
    target_date: date = Query(..., description="Date to compare (format: YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    Generate price change report for a specific date compared to previous day.

    Returns:
    - Price changes for all products and retailers
    - Change ratio calculated as: (現價/官方售價) - (前一天價格/官方售價)
    - Status: '上升' (increase), '下降' (decrease), '價平' (no change)

    Color coding guide:
    - 上升 (increase): Green background
    - 下降 (decrease): Red background
    - 價平 (no change): Gray background
    """
    from datetime import timedelta

    try:
        price_service = PriceService()
        changes = price_service.get_price_changes(db, target_date)

        previous_date = target_date - timedelta(days=1)

        return PriceChangeReport(
            date=target_date,
            previous_date=previous_date,
            changes=changes
        )

    except Exception as e:
        logger.error(f"Error generating price change report: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating report: {str(e)}"
        )


@router.get("/best-prices")
def get_best_prices(
    model: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get the best (lowest) prices for products.

    - **model**: Optional model filter (e.g., 'iPhone 17')

    Returns:
    - Lowest price for each product
    - Retailer offering the lowest price
    - Savings compared to official price
    - Discount percentage
    """
    try:
        price_service = PriceService()
        results = price_service.find_lowest_prices(db, model=model)

        if not results:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No price data found"
            )

        return {
            "best_prices": results,
            "total_products": len(results)
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting best prices: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving best prices: {str(e)}"
        )


@router.get("/summary")
def get_report_summary(db: Session = Depends(get_db)):
    """
    Get overall summary statistics.

    Returns:
    - Total number of products tracked
    - Total number of retailers
    - Average discount across all products
    - Most recent scraping timestamp
    """
    from ..models import Product, Retailer, Price
    from sqlalchemy import func

    try:
        total_products = db.query(Product).count()
        total_retailers = db.query(Retailer).filter(Retailer.active == True).count()

        # Get most recent scraping time
        latest_scrape = db.query(func.max(Price.scraped_at)).scalar()

        # Calculate average discount
        price_service = PriceService()
        best_prices = price_service.find_lowest_prices(db)

        avg_discount = 0
        if best_prices:
            avg_discount = sum(p["discount_percentage"] for p in best_prices) / len(best_prices)

        return {
            "total_products": total_products,
            "total_retailers": total_retailers,
            "latest_scrape": latest_scrape,
            "average_discount_percentage": round(avg_discount, 2),
            "products_with_prices": len(best_prices)
        }

    except Exception as e:
        logger.error(f"Error generating summary: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating summary: {str(e)}"
        )
