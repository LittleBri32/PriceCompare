// Utility functions for formatting and display

/**
 * Format price to Taiwan dollar format
 */
export function formatPrice(price: number): string {
  return new Intl.NumberFormat('zh-TW', {
    style: 'currency',
    currency: 'TWD',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(price);
}

/**
 * Format date to readable format
 */
export function formatDate(dateString: string): string {
  const date = new Date(dateString);
  return new Intl.DateTimeFormat('zh-TW', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(date);
}

/**
 * Format datetime to readable format
 */
export function formatDateTime(dateString: string): string {
  const date = new Date(dateString);
  return new Intl.DateTimeFormat('zh-TW', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

/**
 * Get stock status color class
 */
export function getStockStatusClass(status?: string): string {
  if (!status) return 'badge-out';

  switch (status) {
    case '現貨':
      return 'badge-available';
    case '預購':
      return 'badge-preorder';
    case '缺貨':
      return 'badge-out';
    default:
      return 'badge-out';
  }
}

/**
 * Calculate discount percentage
 */
export function calculateDiscount(price: number, officialPrice: number): number {
  if (officialPrice === 0) return 0;
  return ((officialPrice - price) / officialPrice) * 100;
}

/**
 * Check if price is the lowest among a list
 */
export function isLowestPrice(price: number, prices: number[]): boolean {
  return price === Math.min(...prices.filter(p => p > 0));
}

/**
 * Group products by model
 */
export function groupProductsByModel<T extends { product: { model: string } }>(
  items: T[]
): Record<string, T[]> {
  return items.reduce((acc, item) => {
    const model = item.product.model;
    if (!acc[model]) {
      acc[model] = [];
    }
    acc[model].push(item);
    return acc;
  }, {} as Record<string, T[]>);
}

import { ProductPriceComparison } from '@/types';
import Papa from 'papaparse';

export function exportToCSV(data: ProductPriceComparison[]) {
  const retailers = ['PChome', 'MOMO', 'Coupang', 'SOGI'];

  // Group products by model inline
  const groupedData = data.reduce((acc, item) => {
    const model = item.product.model;
    if (!acc[model]) {
      acc[model] = [];
    }
    acc[model].push(item);
    return acc;
  }, {} as Record<string, ProductPriceComparison[]>);
  const models = Object.keys(groupedData);

  const csvData: (string | number)[][] = [];

  // Header row
  const header = ['Model', 'Capacity', 'Official Price', ...retailers.map(r => `${r} Price`), ...retailers.map(r => `${r} Stock`)];
  csvData.push(header);

  // Data rows
  models.forEach(model => {
    const capacities = Array.from(new Set(groupedData[model].map(item => item.product.capacity))).sort();
    capacities.forEach(capacity => {
      const productComparison = groupedData[model].find(item => item.product.capacity === capacity);
      if (productComparison) {
        const row: (string | number)[] = [
          model,
          capacity,
          productComparison.product.official_price,
        ];
        retailers.forEach(retailer => {
            const priceInfo = productComparison.prices.find(p => p.retailer_name === retailer);
            row.push(priceInfo?.price ?? '');
        });
        retailers.forEach(retailer => {
            const priceInfo = productComparison.prices.find(p => p.retailer_name === retailer);
            row.push(priceInfo?.stock_status ?? 'N/A');
        });
        csvData.push(row);
      }
    });
  });

  const csv = Papa.unparse(csvData);
  const blob = new Blob(["\uFEFF" + csv], { type: 'text/csv;charset=utf-8;' });
  const link = document.createElement('a');
  const url = URL.createObjectURL(blob);
  link.setAttribute('href', url);
  link.setAttribute('download', `price-comparison-${new Date().toISOString().split('T')[0]}.csv`);
  link.style.visibility = 'hidden';
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}
