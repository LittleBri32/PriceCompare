from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from loguru import logger
from sqlalchemy.orm import Session
from ..database import SessionLocal
from ..config import get_settings
from .price_service import ScraperService

settings = get_settings()


class SchedulerService:
    """Service for scheduling automated price scraping"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.is_running = False

    async def scrape_job(self):
        """Job to scrape all products from all retailers"""
        logger.info("Starting scheduled scraping job...")

        db: Session = SessionLocal()
        try:
            scraper_service = ScraperService(db)
            result = await scraper_service.scrape_all_products()

            logger.info(f"Scheduled scraping completed: {result['message']}")
            logger.info(f"Products scraped: {result['products_scraped']}")
            logger.info(f"Retailers scraped: {result['retailers_scraped']}")
            logger.info(f"Prices collected: {result['prices_collected']}")

            if result['errors']:
                logger.error(f"Errors during scraping: {result['errors']}")

        except Exception as e:
            logger.error(f"Error in scheduled scraping job: {e}")
        finally:
            db.close()

    def start(self):
        """Start the scheduler with configured schedule"""
        if self.is_running:
            logger.warning("Scheduler is already running")
            return

        try:
            # Parse cron schedule from settings
            # Default: "0 2 * * *" (Every day at 2 AM)
            cron_parts = settings.SCRAPING_SCHEDULE.split()

            if len(cron_parts) == 5:
                minute, hour, day, month, day_of_week = cron_parts
                trigger = CronTrigger(
                    minute=minute,
                    hour=hour,
                    day=day,
                    month=month,
                    day_of_week=day_of_week
                )
            else:
                logger.error(f"Invalid cron schedule: {settings.SCRAPING_SCHEDULE}")
                logger.info("Using default schedule: Daily at 2 AM")
                trigger = CronTrigger(hour=2, minute=0)

            # Add the scraping job
            self.scheduler.add_job(
                self.scrape_job,
                trigger=trigger,
                id="price_scraping_job",
                name="Automated Price Scraping",
                replace_existing=True
            )

            # Start the scheduler
            self.scheduler.start()
            self.is_running = True

            logger.info(f"Scheduler started with schedule: {settings.SCRAPING_SCHEDULE}")

        except Exception as e:
            logger.error(f"Error starting scheduler: {e}")
            raise

    def stop(self):
        """Stop the scheduler"""
        if not self.is_running:
            logger.warning("Scheduler is not running")
            return

        self.scheduler.shutdown()
        self.is_running = False
        logger.info("Scheduler stopped")

    def trigger_now(self):
        """Manually trigger the scraping job immediately"""
        if not self.is_running:
            logger.warning("Scheduler is not running. Starting scheduler first...")
            self.start()

        try:
            # Run the job immediately in the background
            self.scheduler.add_job(
                self.scrape_job,
                'date',  # Run once at a specific time
                id="manual_scraping_job",
                name="Manual Price Scraping",
                replace_existing=True
            )
            logger.info("Manual scraping job triggered")

        except Exception as e:
            logger.error(f"Error triggering manual scraping: {e}")
            raise


# Global scheduler instance
scheduler_service = SchedulerService()
