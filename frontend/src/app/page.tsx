'use client';

import { useEffect, useState } from 'react';
import { fetchLatestPrices, fetchReportSummary, triggerScheduledScraping } from '@/lib/api';
import { ProductPriceComparison, ReportSummary } from '@/types';
import PriceTable from '@/components/PriceTable';
import LoadingSpinner from '@/components/LoadingSpinner';
import { formatDateTime } from '@/lib/utils';

export default function Home() {
  const [prices, setPrices] = useState<ProductPriceComparison[]>([]);
  const [summary, setSummary] = useState<ReportSummary | null>(null);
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
        fetchReportSummary(),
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
      await triggerScheduledScraping();
      alert('開始爬取價格資料，請稍後重新整理頁面查看最新資料');
    } catch (err) {
      console.error('Error triggering scraping:', err);
      alert('觸發爬取失敗，請稍後再試');
    } finally {
      setScraping(false);
    }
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
      {/* Summary Section */}
      {summary && (
        <div className="mb-6 grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-white p-4 rounded-lg shadow">
            <h3 className="text-sm text-gray-600 mb-1">追蹤產品數</h3>
            <p className="text-2xl font-bold text-blue-600">{summary.total_products}</p>
          </div>
          <div className="bg-white p-4 rounded-lg shadow">
            <h3 className="text-sm text-gray-600 mb-1">零售商數</h3>
            <p className="text-2xl font-bold text-green-600">{summary.total_retailers}</p>
          </div>
          <div className="bg-white p-4 rounded-lg shadow">
            <h3 className="text-sm text-gray-600 mb-1">平均折扣</h3>
            <p className="text-2xl font-bold text-orange-600">
              {summary.average_discount_percentage.toFixed(1)}%
            </p>
          </div>
          <div className="bg-white p-4 rounded-lg shadow">
            <h3 className="text-sm text-gray-600 mb-1">最後更新</h3>
            <p className="text-sm font-medium text-gray-800">
              {summary.latest_scrape
                ? formatDateTime(summary.latest_scrape)
                : '尚無資料'}
            </p>
          </div>
        </div>
      )}

      {/* Actions */}
      <div className="mb-6 flex gap-4">
        <button
          onClick={loadData}
          disabled={loading}
          className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400 transition-colors"
        >
          重新整理
        </button>
        <button
          onClick={handleManualScrape}
          disabled={scraping}
          className="px-6 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:bg-gray-400 transition-colors"
        >
          {scraping ? '爬取中...' : '手動爬取價格'}
        </button>
      </div>

      {/* Title */}
      <div className="mb-6">
        <h2 className="text-3xl font-bold text-gray-800">iPhone 價格總覽</h2>
        <p className="text-gray-600 mt-2">
          即時追蹤 MOMO、PChome、Coupang、SOGI 的 iPhone 價格
        </p>
      </div>

      {/* Price Table */}
      <PriceTable data={prices} />

      {/* Info Section */}
      <div className="mt-8 p-6 bg-blue-50 rounded-lg">
        <h3 className="font-semibold text-lg mb-3">說明:</h3>
        <ul className="list-disc list-inside space-y-2 text-sm text-gray-700">
          <li>價格會自動每天更新一次</li>
          <li>最低價格會以綠色底色標示</li>
          <li>現貨、預購、缺貨狀態會以不同顏色標籤顯示</li>
          <li>MOMO 的優惠券可用狀態會特別標示</li>
          <li>Coupang 的酷澎幣回饋資訊會顯示在價格下方</li>
          <li>點擊價格可直接前往該商品頁面</li>
        </ul>
      </div>
    </div>
  );
}
