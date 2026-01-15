from typing import Dict, Any

# In-memory storage for background task progress
scraping_progress: Dict[str, Any] = {
    "is_running": False,
    "progress": 0,
    "total": 0,
    "scraped": 0,
    "message": "Not started"
}

def get_scraping_status() -> Dict[str, Any]:
    """Get the current status of the scraping task."""
    return scraping_progress

def set_scraping_status(status: Dict[str, Any]):
    """Set the status of the scraping task."""
    global scraping_progress
    scraping_progress.update(status)

def reset_scraping_status():
    """Reset the scraping status."""
    global scraping_progress
    scraping_progress = {
        "is_running": False,
        "progress": 0,
        "total": 0,
        "scraped": 0,
        "message": "Not started"
    }
