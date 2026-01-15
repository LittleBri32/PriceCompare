from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager

from .config import get_settings
from .database import init_db
from .api import products, prices, reports, retailers

# Core functionality
from .core.logging import setup_logging, get_logger_with_context
from .core.exceptions import (
    AppException,
    app_exception_handler,
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)
from .middleware.request_id import RequestIDMiddleware

settings = get_settings()

# Setup logging with structured format
setup_logging(
    log_level=settings.LOG_LEVEL,
    enable_file_logging=True
)

logger = get_logger_with_context("system")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting PriceComparer API...")

    # Initialize database
    init_db()
    logger.info("Database initialized")

    yield

    # Shutdown
    logger.info("Shutting down PriceComparer API...")


# Create FastAPI application
app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Price comparison system for tracking iPhone prices across multiple retailers",
    lifespan=lifespan
)

# Add middleware
# Request ID tracking (should be first for logging)
app.add_middleware(RequestIDMiddleware)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register exception handlers
app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Include routers
app.include_router(products.router, prefix=f"{settings.API_V1_PREFIX}/products", tags=["products"])
app.include_router(prices.router, prefix=f"{settings.API_V1_PREFIX}/prices", tags=["prices"])
app.include_router(reports.router, prefix=f"{settings.API_V1_PREFIX}/reports", tags=["reports"])
app.include_router(retailers.router, prefix=f"{settings.API_V1_PREFIX}/retailers", tags=["retailers"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Welcome to PriceComparer API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "PriceComparer API"
    }
