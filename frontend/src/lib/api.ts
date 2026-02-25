import axios from 'axios';
import {
  Product,
  ProductPriceComparison,
  ScrapeResult,
  Price,
  Summary,
  ScrapingStatus,
  Retailer
} from '@/types';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Products API
export async function fetchProducts(filters?: {
  category?: string;
  model?: string;
}): Promise<Product[]> {
  const params = new URLSearchParams();
  if (filters?.category) params.append('category', filters.category);
  if (filters?.model) params.append('model', filters.model);

  const response = await api.get(`/api/products?${params.toString()}`);
  return response.data;
}

export async function fetchProductById(id: number): Promise<Product> {
  const response = await api.get(`/api/products/${id}`);
  return response.data;
}

export async function createProduct(product: Omit<Product, 'id' | 'created_at'>): Promise<Product> {
  const response = await api.post('/api/products', product);
  return response.data;
}

export async function deleteProduct(id: number): Promise<void> {
  await api.delete(`/api/products/${id}`);
}

// Prices API
export async function fetchLatestPrices(): Promise<ProductPriceComparison[]> {
  const response = await api.get('/api/prices/latest');
  return response.data;
}

export async function fetchPriceHistory(
  productId: number,
  days: number = 7,
  retailerId?: number
): Promise<Price[]> {
  const params = new URLSearchParams({
    product_id: productId.toString(),
    days: days.toString(),
  });
  if (retailerId) params.append('retailer_id', retailerId.toString());

  const response = await api.get(`/api/prices/history?${params.toString()}`);
  return response.data;
}

export async function comparePricesByDate(date: string): Promise<Price[]> {
  const response = await api.get(`/api/prices/compare?target_date=${date}`);
  return response.data;
}

export async function triggerScraping(request?: {
  product_ids?: number[];
  retailer_ids?: number[];
}): Promise<ScrapeResult> {
  // Explicitly setting the endpoint to /api/prices/scrape
  const response = await api.post('/api/prices/scrape', request || {});
  return response.data;
}

export async function fetchScrapingStatus(): Promise<ScrapingStatus> {
  const response = await api.get('/api/prices/scrape/status');
  return response.data;
}

// Retailers API
export async function fetchRetailers(): Promise<Retailer[]> {
  const response = await api.get('/api/retailers');
  return response.data;
}

// Reports API
export async function fetchSummary(): Promise<Summary> {
  const response = await api.get('/api/reports/summary');
  return response.data;
}

// Health check
export async function checkHealth(): Promise<{ status: string; service: string }> {
  const response = await api.get('/health');
  return response.data;
}