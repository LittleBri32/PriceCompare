'use client';

import { useEffect, useState } from 'react';
import { fetchLatestPrices, triggerScraping, fetchSummary } from '@/lib/api';
import { ProductPriceComparison, Summary } from '@/types';
import PriceTable from '@/components/PriceTable';
import LoadingSpinner from '@/components/LoadingSpinner';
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
    <div className="bg-white p-4 rounded-lg shadow">
      <h3 className="text-sm font-medium text-gray-500">{title}</h3>
      <p className="mt-1 text-2xl font-semibold text-gray-900">
        {value}
        {unit && <span className="text-sm font-medium text-gray-500 ml-1">{unit}</span>}
      </p>
    </div>
  );
}

export default function Home() {
  const [prices, setPrices] = useState<ProductPriceComparison[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [scraping, setScraping] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);

      const [pricesData, summaryData] = await Promise.all([
        fetchLatestPrices(),
        fetchSummary(),
      ]);

      setPrices(pricesData);
      setSummary(summaryData);
    } catch (err) {
      console.error('Error loading data:', err);
      setError('載入資料時發生錯誤，請稍後再試');
    } finally {
      setLoading(false);
    }
  };

  const handleManualScrape = async () => {
    try {
      setScraping(true);
      await triggerScraping();
      alert('開始爬取價格資料，請稍後重新整理頁面查看最新資料');
      await loadData(); // Reload data after scraping
    } catch (err) {
      console.error('Error triggering scraping:', err);
      alert('觸發爬取失敗，請稍後再試');
    } finally {
      setScraping(false);
    }
  };

  const handleExport = () => {
    exportToCSV(prices);
  };

  if (loading) {
    return <LoadingSpinner />;
  }

  if (error) {
    return (
      <div className="text-center py-12">
        <p className="text-red-600 text-lg mb-4">{error}</p>
        <button
          onClick={loadData}
          className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
        >
          重新載入
        </button>
      </div>
    );
  }

  return (
    <div>
      {/* Title */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-gray-800">Apple 產品價格總覽</h1>
        <p className="text-sm text-gray-500 mt-1">
          {new Date().toLocaleDateString('zh-TW', { year: 'numeric', month: 'long', day: 'numeric' })}
        </p>
      </div>

      {/* Summary Section */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <SummaryCard title="追蹤產品總數" value={summary.total_products.toString()} unit="項" />
          <SummaryCard title="追蹤零售商" value={summary.total_retailers.toString()} unit="家" />
          <SummaryCard title="平均折扣" value={`${summary.average_discount_percentage.toFixed(2)}%`} />
          <SummaryCard title="最近更新時間" value={formatLatestScrape(summary.latest_scrape)} />
        </div>
      )}

      {/* Actions */}
      <div className="mb-6 flex gap-4">
        <button
          onClick={loadData}
          disabled={loading || scraping}
          className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400 transition-colors"
        >
          重新整理
        </button>
        <button
          onClick={handleManualScrape}
          disabled={scraping}
          className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:bg-gray-400 transition-colors"
        >
          {scraping ? '爬取中...' : '手動更新價格'}
        </button>
        <button
          onClick={handleExport}
          className="px-6 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700 disabled:bg-gray-400 transition-colors"
        >
          匯出 CSV
        </button>
      </div>
      
      {/* Price Table */}
      <PriceTable data={prices} />

      {/* Info Section */}
      <div className="mt-8 p-6 bg-blue-50 rounded-lg">
        <h3 className="font-semibold text-lg mb-3">說明:</h3>
        <ul className="list-disc list-inside space-y-2 text-sm text-gray-700">
          <li>點擊「手動更新價格」按鈕來獲取即時報價。</li>
          <li>系統會自動標示最低價格的產品 (綠色)。</li>
          <li>庫存狀態會以不同顏色標籤顯示：<span className="font-bold text-green-600">現貨</span>, <span className="font-bold text-orange-500">預購</span>, <span className="font-bold text-red-600">缺貨</span>.</li>
          <li>MOMO 的優惠券和 Coupang 的酷澎幣回饋會特別註記。</li>
          <li>點擊價格可直接前往該商品頁面。</li>
        </ul>
      </div>
    </div>
  );
}
