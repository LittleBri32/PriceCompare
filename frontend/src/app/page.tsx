'use client';

import { useEffect, useState, useRef } from 'react';
import {
  fetchLatestPrices,
  triggerScraping,
  fetchSummary,
  fetchScrapingStatus,
  fetchProducts,
  fetchRetailers
} from '@/lib/api';
import { Product, ProductPriceComparison, Summary, ScrapingStatus, Retailer } from '@/types';
import PriceTable from '@/components/PriceTable';
import LoadingSpinner from '@/components/LoadingSpinner';
import ProductSelectModal from '@/components/ProductSelectModal';
import ProductManageModal from '@/components/ProductManageModal';
import RetailerSelectModal from '@/components/RetailerSelectModal';
import { exportToCSV } from '@/lib/utils';

function formatLatestScrape(isoString: string) {
  if (!isoString) return 'N/A';
  try {
    const date = new Date(isoString);
    return date.toLocaleString('zh-TW', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch (e) {
    return 'Invalid Date';
  }
}

function SummaryCard({ title, value, unit }: { title: string; value: string; unit?: string }) {
  return (
    <div className="bg-white p-4 rounded-lg shadow-sm border border-gray-100">
      <h3 className="text-sm font-medium text-gray-500">{title}</h3>
      <p className="mt-1 text-2xl font-semibold text-primary">
        {value}
        {unit && <span className="text-sm font-medium text-gray-400 ml-1">{unit}</span>}
      </p>
    </div>
  );
}

function ProgressBar({ progress, message }: { progress: number; message: string }) {
  return (
    <div className="w-full bg-gray-100 rounded-full h-8 my-4 border border-gray-200 overflow-hidden">
      <div
        className="bg-secondary h-8 rounded-full text-white text-sm flex items-center justify-center transition-all duration-500 ease-out shadow-inner"
        style={{ width: `${progress}%` }}
      >
        {`${Math.round(progress)}%`}
      </div>
      <p className="text-center text-xs font-medium text-gray-500 mt-1">{message}</p>
    </div>
  );
}

const CATEGORIES = [
  { label: 'iPhone', value: 'iPhone' },
  { label: 'iPad', value: 'iPad' },
  { label: 'AirPods', value: 'AirPods' },
  { label: 'Apple Watch', value: 'Watch' },
];

export default function Home() {
  const [prices, setPrices] = useState<ProductPriceComparison[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [scrapingStatus, setScrapingStatus] = useState<ScrapingStatus | null>(null);
  const [allProducts, setAllProducts] = useState<Product[]>([]);
  const [allRetailers, setAllRetailers] = useState<Retailer[]>([]);
  const [showRetailerModal, setShowRetailerModal] = useState(false);
  const [showSelectModal, setShowSelectModal] = useState(false);
  const [showManageModal, setShowManageModal] = useState(false);
  const [pendingRetailerIds, setPendingRetailerIds] = useState<number[]>([]);
  const [activeCategory, setActiveCategory] = useState<string>('iPhone');
  const pollingRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    loadData();
    checkScrapingStatus();
  }, []);

  const checkScrapingStatus = async () => {
    try {
      const status = await fetchScrapingStatus();
      setScrapingStatus(status);
      if (status.is_running && !pollingRef.current) {
        startPolling();
      }
    } catch (err) {
      console.error('Error checking scraping status:', err);
    }
  };
  
  const startPolling = () => {
    if (pollingRef.current) return;
    pollingRef.current = setInterval(async () => {
      try {
        const status = await fetchScrapingStatus();
        setScrapingStatus(status);
        if (!status.is_running) {
          stopPolling();
          await loadData();
        }
      } catch (err) {
        console.error('Error polling scraping status:', err);
        stopPolling();
      }
    }, 2000);
  };

  const stopPolling = () => {
    if (pollingRef.current) {
      clearInterval(pollingRef.current);
      pollingRef.current = null;
    }
  };

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      const [pricesData, summaryData, productsData, retailersData] = await Promise.all([
        fetchLatestPrices(),
        fetchSummary(),
        fetchProducts(),
        fetchRetailers(),
      ]);
      setPrices(pricesData);
      setSummary(summaryData);
      setAllProducts(productsData);
      setAllRetailers(retailersData);
    } catch (err) {
      console.error('Error loading data:', err);
      setError('載入資料時發生錯誤，請稍後再試');
    } finally {
      setLoading(false);
    }
  };

  const handleOpenScrapeModal = () => {
    setShowRetailerModal(true);
  };

  const handleRetailerSelected = (retailerIds: number[]) => {
    setShowRetailerModal(false);
    setPendingRetailerIds(retailerIds);
    setShowSelectModal(true);
  };

  const handleScrapeSelected = async (selectedIds: number[]) => {
    setShowSelectModal(false);
    try {
      if (selectedIds.length === 0) {
        return;
      }
      await triggerScraping({ product_ids: selectedIds, retailer_ids: pendingRetailerIds });
      alert(`已開始在背景爬取 ${selectedIds.length} 款產品，請稍候。`);
      startPolling();
    } catch (err) {
      console.error('Error triggering scraping:', err);
      alert('觸發爬取失敗，請稍後再試');
    }
  };

  const handleExport = () => {
    exportToCSV(filteredPrices);
  };

  const filteredPrices = prices.filter(p => p.product.category === activeCategory);

  if (loading) {
    return <LoadingSpinner />;
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-red-600 text-lg mb-4">{error}</p>
        <button
          onClick={loadData}
          className="px-6 py-2 bg-primary text-white rounded-lg hover:bg-black transition-colors"
        >
          重新載入
        </button>
      </div>
    );
  }

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-primary">Apple 產品價格總覽</h1>
        <p className="text-sm text-gray-400 mt-1 uppercase tracking-wider font-medium">
          {new Date().toLocaleDateString('zh-TW', { year: 'numeric', month: 'long', day: 'numeric' })}
        </p>
      </div>

      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <SummaryCard title="追蹤產品總數" value={summary.total_products.toString()} unit="項" />
          <SummaryCard title="追蹤零售商" value={summary.total_retailers.toString()} unit="家" />
          <SummaryCard title="平均折扣" value={`${summary.average_discount_percentage.toFixed(2)}%`} />
          <SummaryCard title="最近更新時間" value={formatLatestScrape(summary.latest_scrape)} />
        </div>
      )}

      <div className="flex gap-1 border-b border-gray-200 mb-6">
        {CATEGORIES.map(cat => {
          const count = prices.filter(p => p.product.category === cat.value).length;
          return (
            <button
              key={cat.value}
              onClick={() => setActiveCategory(cat.value)}
              className={`px-4 py-2 text-sm font-medium rounded-t-lg transition-colors ${
                activeCategory === cat.value
                  ? 'border-b-2 border-primary text-primary bg-white'
                  : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
              }`}
            >
              {cat.label} ({count})
            </button>
          );
        })}
      </div>

      <div className="mb-6 flex flex-wrap gap-3">
        <button
          onClick={handleOpenScrapeModal}
          disabled={scrapingStatus?.is_running}
          className="px-5 py-2 border-2 border-primary text-primary rounded-md hover:bg-primary hover:text-white disabled:opacity-50 transition-all font-medium text-sm"
        >
          {scrapingStatus?.is_running ? '爬取中...' : '手動更新價格'}
        </button>
        <button
          onClick={loadData}
          disabled={scrapingStatus?.is_running}
          className="px-5 py-2 border-2 border-primary text-primary rounded-md hover:bg-primary hover:text-white disabled:opacity-50 transition-all font-medium text-sm"
        >
          重新整理
        </button>
        <button
          onClick={handleExport}
          className="px-5 py-2 border-2 border-primary text-primary rounded-md hover:bg-primary hover:text-white transition-all font-medium text-sm"
        >
          匯出 CSV
        </button>
        <button
          onClick={() => setShowManageModal(true)}
          className="px-5 py-2 border-2 border-primary text-primary rounded-md hover:bg-primary hover:text-white transition-all font-medium text-sm"
        >
          管理產品
        </button>
      </div>

      {scrapingStatus?.is_running && (
        <ProgressBar
          progress={scrapingStatus.progress}
          message={scrapingStatus.message}
        />
      )}
      
      <div className="bg-white rounded-lg shadow-sm border border-gray-100 overflow-hidden">
        <PriceTable data={filteredPrices} />
      </div>

      <div className="mt-8 p-6 bg-gray-50 border-l-4 border-secondary rounded-r-lg">
        <h3 className="font-bold text-primary text-lg mb-3 flex items-center">
          <span className="mr-2">ℹ️</span> 系統說明
        </h3>
        <ul className="list-disc list-inside space-y-2 text-sm text-gray-600">
          <li>點擊「手動更新價格」按鈕來選擇要爬取的產品。</li>
          <li>系統會自動標示最低價格的產品 (表格加框)。</li>
          <li>庫存狀態會以不同顏色標籤顯示：<span className="font-bold text-secondary">現貨</span>, <span className="font-bold text-yellow-600">預購</span>, <span className="font-bold text-gray-400">缺貨</span>.</li>
          <li>MOMO 的優惠券和 Coupang 的酷澎幣回饋會特別註記。</li>
          <li>點擊價格可直接前往該商品頁面。</li>
        </ul>
      </div>

      <RetailerSelectModal
        retailers={allRetailers}
        isOpen={showRetailerModal}
        onClose={() => setShowRetailerModal(false)}
        onConfirm={handleRetailerSelected}
      />

      <ProductSelectModal
        products={allProducts}
        isOpen={showSelectModal}
        onClose={() => setShowSelectModal(false)}
        onConfirm={handleScrapeSelected}
        isLoading={scrapingStatus?.is_running}
      />

      <ProductManageModal
        products={allProducts}
        isOpen={showManageModal}
        onClose={() => setShowManageModal(false)}
        onProductsChange={loadData}
      />
    </div>
  );
}