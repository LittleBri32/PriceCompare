// Product Types
export interface Product {
  id: number;
  category: string;
  model: string;
  capacity: string;
  official_price: number;
  created_at: string;
}

// Retailer Types
export interface Retailer {
  id: number;
  name: string;
  url?: string;
  active: boolean;
  created_at: string;
}

// Price Types
export interface Price {
  id: number;
  product_id: number;
  retailer_id: number;
  price: number;
  stock_status?: string;
  product_url?: string;
  has_coupon: boolean;
  cashback_note?: string;
  includes_accessories: boolean;
  scraped_at: string;
}

// Retailer Price (for display)
export interface RetailerPrice {
  retailer_name: string;
  price: number;
  stock_status?: string;
  product_url?: string;
  has_coupon: boolean;
  cashback_note?: string;
  includes_accessories: boolean;
  scraped_at: string;
}

// Product Price Comparison
export interface ProductPriceComparison {
  product: Product;
  prices: RetailerPrice[];
  lowest_price?: number;
  lowest_retailer?: string;
}

// Price Change
export interface PriceChange {
  product: Product;
  retailer_name: string;
  current_price: number;
  previous_price?: number;
  price_change?: number;
  price_change_ratio?: number;
  status: '價平' | '上升' | '下降';
  official_price: number;
}

// Price Change Report
export interface PriceChangeReport {
  date: string;
  previous_date?: string;
  changes: PriceChange[];
}

// API Response
export interface APIResponse<T = any> {
  success: boolean;
  message: string;
  data?: T;
}

// Scrape Result
export interface ScrapeResult {
  success: boolean;
  message: string;
  products_scraped: number;
  retailers_scraped: number;
  prices_collected: number;
  errors: string[];
}

// Report Summary
export interface ReportSummary {
  total_products: number;
  total_retailers: number;
  latest_scrape?: string;
  average_discount_percentage: number;
  products_with_prices: number;
}

// Best Price
export interface BestPrice {
  product: Product;
  lowest_price: number;
  retailer: string;
  stock_status?: string;
  product_url?: string;
  savings: number;
  discount_percentage: number;
}
