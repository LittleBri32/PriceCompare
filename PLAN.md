# PriceComparer Implementation Plan

This document contains the complete implementation plan for the PriceComparer system.

## Quick Start

1. Clone the repository
2. Copy environment files: `cp backend/.env.example backend/.env` and `cp frontend/.env.example frontend/.env`
3. Start the system: `docker-compose up --build`
4. Access the frontend at http://localhost:3000
5. API docs available at http://localhost:8000/docs

## Project Overview

Build a price comparison system for Apple products (iPhone, iPad, AirPods, Apple Watch) across multiple Taiwanese retailers (MOMO, PChome, Coupang, SOGI) with automated web scraping, historical price tracking, and visual price change reports.

## Architecture Decisions

- **Backend**: Python FastAPI + PostgreSQL
- **Frontend**: Next.js 14 + TypeScript + Tailwind CSS
- **Data Collection**: Automated web scraping with BeautifulSoup4/Playwright
- **Deployment**: Docker Compose (Backend, Frontend, PostgreSQL, Redis)
- **Caching**: Redis for scraping rate limiting and caching
- **Scheduling**: APScheduler for automated price checks

## Key Features

1. **Automated Price Scraping**: Daily automated scraping of Apple product prices from 4 major retailers
2. **Multi-Category Support**: Track prices for iPhone, iPad, AirPods, and Apple Watch products
3. **Price Comparison Table**: Visual table showing current prices across all models and capacities
4. **Price Change Reports**: Daily reports showing price changes with color-coded indicators
5. **Stock Status Tracking**: Real-time tracking of iPhone availability (現貨/預購/缺貨)
6. **Special Features** (iPhone only):
   - MOMO coupon detection
   - Coupang cashback (酷澎幣) information
   - Accessories inclusion detection
7. **Lowest Price Highlighting**: Automatic identification of best deals
8. **Flexible Capacity Handling**: Support for different capacity formats (storage, screen size, variants)

## Database Schema

### Products Table
- Stores Apple product information across multiple categories
- **category**: Product category (iPhone, iPad, AirPods, Watch)
- **model**: Product model name (e.g., "iPhone 17 Pro", "iPad Air 7 (M3) 11吋")
- **capacity**: Flexible field for product variants:
  - Storage capacity for iPhone/iPad (256GB, 512GB, 1TB, 2TB)
  - Screen size for Watch (42mm, 46mm, 49mm)
  - Variant type for AirPods (標準, 主動降噪款)
- **official_price**: Official Taiwan retail price in NTD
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

#### Capacity Format Handling
Different retailers use different capacity formats in their search results:
- **PChome & MOMO**: Often use "256G" instead of "256GB"
- **Coupang & SOGI**: Usually use "256GB"
- Scrapers should handle both formats when building search queries

#### Product-Specific Features
- **Stock Status Detection** (iPhone only): Parse for 現貨/預購/缺貨
- **MOMO Coupon Detection** (iPhone only): Check for coupon availability in product page
- **Coupang Cashback** (iPhone only): Extract 酷澎幣 information from detail page
- **Product Links**: Always capture direct product page URLs for all categories

#### Retailer-Specific Stock Detection Rules

**MOMO**:
- Right corner displays "速" = In stock (現貨)
- Right corner displays "登記" = Out of stock (缺貨)
- Only record prices when in stock
- Always save product_url even when out of stock

**PChome**:
- Check if dropdown selection is available
- Available dropdown = In stock
- Disabled dropdown = Out of stock

**Coupang**:
- No search results = Out of stock (缺貨)
- Search results found = In stock

**SOGI**:
- Use Google search with "型號 + 容量 + 手機王" format
- Extract sogi.com.tw product page link from Google results
- Visit the product page to get price

#### Exclusion Rules

1. **Refurbished Products** (福利品):
   - Keywords: 福利品, 二手, 整新, 展示機, Demo, refurbished, used, 官翻, 翻新
   - All retailers must filter out refurbished products

2. **Dealer Listings** (經銷放盤):
   - Price >= 100,000 AND price > official_price * 3 = Dealer listing
   - These are wholesale/dealer prices, not for end consumers
   - Should be filtered in service layer

3. **Accessory Products**:
   - Check if title contains product model
   - Exclude phone cases, screen protectors, etc.

#### Product Aliases

- iPad11 11吋（2025）= iPad A16
- Scrapers may need to try multiple names to find products

### Initial Setup
After first deployment, you'll need to:

1. Seed the database with products and retailers:
   - 4 retailers (MOMO, PChome, Coupang, SOGI)
   - 45 Apple products across 4 categories:
     - 12 iPhone models (iPhone 17, Air, Pro, Pro Max)
     - 24 iPad models (iPad 11, iPad 10, Air 7, Pro)
     - 4 AirPods models (Pro 3, Pro 2, AirPods 4)
     - 5 Apple Watch models (Series 11, SE3, Ultra 3)
2. Run initial scraping to populate price data
3. Verify data accuracy and adjust CSS selectors as needed

### Future Enhancements

Post-MVP features to consider:
- Price alert notifications (email/LINE)
- Price prediction using ML and historical data
- Support for more retailers
- Support for other product categories (Mac, Vision Pro)
- Export reports to Excel/PDF
- Mobile app or responsive mobile UI
- User authentication and personalization
- Price history charts and trend visualization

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
