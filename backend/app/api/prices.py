from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date, datetime
from loguru import logger

from ..database import get_db
from ..models import Price as PriceModel
from ..schemas import (
    Price,
    ProductPriceComparison,
    ScrapeRequest,
    ScrapeResult,
    APIResponse
)
from ..services.price_service import PriceService, ScraperService
from ..services.scheduler import scheduler_service

router = APIRouter()


@router.get("/latest", response_model=List[ProductPriceComparison])
def get_latest_prices(db: Session = Depends(get_db)):
    """
    Get the latest prices for all products across all retailers.

    Returns a comprehensive comparison with:
    - All product details
    - Latest price from each retailer
    - Lowest price and retailer
    - Stock status and additional info
    """
    try:
        price_service = PriceService()
        result = price_service.get_latest_prices(db)
        return result
    except Exception as e:
        logger.error(f"Error getting latest prices: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving latest prices: {str(e)}"
        )


@router.get("/history")
def get_price_history(
    product_id: int,
    days: int = 7,
    retailer_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    Get historical prices for a specific product.

    - **product_id**: Product ID
    - **days**: Number of days of history to retrieve (default: 7)
    - **retailer_id**: Optional retailer ID filter
    """
    from datetime import timedelta
    from sqlalchemy import and_, func

    start_date = datetime.now() - timedelta(days=days)

    query = db.query(PriceModel).filter(
        and_(
            PriceModel.product_id == product_id,
            PriceModel.scraped_at >= start_date
        )
    )

    if retailer_id:
        query = query.filter(PriceModel.retailer_id == retailer_id)

    prices = query.order_by(PriceModel.scraped_at.desc()).all()

    return prices


@router.get("/compare")
def compare_prices_by_date(
    target_date: date,
    db: Session = Depends(get_db)
):
    """
    Get prices for all products on a specific date.

    - **target_date**: Date to get prices for (format: YYYY-MM-DD)
    """
    from sqlalchemy import func, and_

    prices = db.query(PriceModel).filter(
        func.date(PriceModel.scraped_at) == target_date
    ).all()

    if not prices:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No price data found for date {target_date}"
        )

    return prices


@router.post("/scrape", response_model=ScrapeResult)
async def trigger_scraping(
    request: ScrapeRequest = ScrapeRequest(),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db)
):
    """
    Manually trigger price scraping.

    - **product_ids**: Optional list of product IDs to scrape (None = all products)
    - **retailer_ids**: Optional list of retailer IDs to scrape (None = all retailers)

    Note: Scraping runs in the background. This endpoint returns immediately.
    """
    try:
        scraper_service = ScraperService(db)

        # Convert retailer IDs to names
        retailer_names = None
        if request.retailer_ids:
            from ..models import Retailer
            retailers = db.query(Retailer).filter(Retailer.id.in_(request.retailer_ids)).all()
            retailer_names = [r.name for r in retailers]

        # Run scraping
        result = await scraper_service.scrape_all_products(
            product_ids=request.product_ids,
            retailer_names=retailer_names
        )

        return ScrapeResult(**result)

    except Exception as e:
        logger.error(f"Error triggering scraping: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error triggering scraping: {str(e)}"
        )


@router.post("/scrape/schedule", response_model=APIResponse)
def trigger_scheduled_scraping():
    """
    Manually trigger the scheduled scraping job immediately.

    This runs the same job that runs automatically on the configured schedule.
    """
    try:
        scheduler_service.trigger_now()
        return APIResponse(
            success=True,
            message="Scraping job triggered successfully"
        )
    except Exception as e:
        logger.error(f"Error triggering scheduled scraping: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error triggering scraping: {str(e)}"
        )
