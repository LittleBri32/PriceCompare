# PriceComparer Implementation Plan

This document contains the complete implementation plan for the PriceComparer system.

## Quick Start

1. Clone the repository
2. Copy environment files: `cp backend/.env.example backend/.env` and `cp frontend/.env.example frontend/.env`
3. Start the system: `docker-compose up --build`
4. Access the frontend at http://localhost:3000
5. API docs available at http://localhost:8000/docs

## Project Overview

Build a price comparison system for iPhones across multiple Taiwanese retailers (MOMO, PChome, Coupang, SOGI) with automated web scraping, historical price tracking, and visual price change reports.

## Architecture Decisions

- **Backend**: Python FastAPI + PostgreSQL
- **Frontend**: Next.js 14 + TypeScript + Tailwind CSS
- **Data Collection**: Automated web scraping with BeautifulSoup4/Playwright
- **Deployment**: Docker Compose (Backend, Frontend, PostgreSQL, Redis)
- **Caching**: Redis for scraping rate limiting and caching
- **Scheduling**: APScheduler for automated price checks

## Key Features

1. **Automated Price Scraping**: Daily automated scraping of iPhone prices from 4 major retailers
2. **Price Comparison Table**: Visual table showing current prices across all models and capacities
3. **Price Change Reports**: Daily reports showing price changes with color-coded indicators
4. **Stock Status Tracking**: Real-time tracking of product availability (現貨/預購/缺貨)
5. **Special Features**:
   - MOMO coupon detection
   - Coupang cashback (酷澎幣) information
   - Accessories inclusion detection
6. **Lowest Price Highlighting**: Automatic identification of best deals

## Database Schema

### Products Table
- Stores iPhone models with capacities and official prices
- Unique constraint on (category, model, capacity)

### Retailers Table
- Stores retailer information (MOMO, PChome, Coupang, SOGI)
- Active flag for enabling/disabling retailers

### Prices Table
- Historical price data with timestamps
- Links to products and retailers
- Stores stock status, coupon info, cashback notes
- Unique constraint on (product_id, retailer_id, date) to prevent duplicates

## API Endpoints

### Products API
- `GET /api/products` - List all products
- `POST /api/products` - Add new product
- `GET /api/products/{id}` - Get product details

### Prices API
- `GET /api/prices/latest` - Get latest prices for all products
- `GET /api/prices/history` - Get historical prices
- `POST /api/prices/scrape` - Trigger manual scraping
- `GET /api/prices/compare` - Compare prices by date

### Reports API
- `GET /api/reports/price-changes` - Price change report
- `GET /api/reports/best-prices` - Best prices for each product
- `GET /api/reports/summary` - Overall statistics

## Implementation Status

All phases completed:
- ✅ Phase 1: Project Setup & Database
- ✅ Phase 2: Web Scrapers
- ✅ Phase 3: Backend API & Services
- ✅ Phase 4: Frontend Setup & Components
- ✅ Phase 5: Frontend Pages
- ✅ Phase 6: Documentation & Deployment
- 🔄 Phase 7: Testing & Refinement (ongoing)

## Important Notes

### Web Scraping
The scrapers are template implementations that need to be adjusted based on the actual HTML structure of each retailer's website. Before running in production:

1. Inspect each retailer's website structure
2. Update CSS selectors in scraper files
3. Test each scraper individually
4. Respect robots.txt and rate limiting

### Initial Setup
After first deployment, you'll need to:

1. Seed the database with products and retailers
2. Run initial scraping to populate price data
3. Verify data accuracy

### Future Enhancements

Post-MVP features to consider:
- Price alert notifications
- Price prediction using ML
- Support for other Apple products
- Export reports to Excel/PDF
- Mobile app
- User authentication and personalization

## Troubleshooting

### Database Connection Issues
- Check DATABASE_URL in backend/.env
- Ensure PostgreSQL container is running
- Verify port 5432 is not in use

### Scraping Failures
- Check website structure hasn't changed
- Verify network connectivity
- Review logs in backend container
- Adjust SCRAPING_DELAY if rate limited

### Frontend Not Loading
- Ensure NEXT_PUBLIC_API_URL is correct
- Check backend is running and healthy
- Verify CORS settings in backend

For detailed implementation information, see the complete plan file.
