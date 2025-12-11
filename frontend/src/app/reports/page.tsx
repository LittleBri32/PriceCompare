'use client';

import { useEffect, useState } from 'react';
import { fetchPriceChanges } from '@/lib/api';
import { PriceChangeReport } from '@/types';
import ReportTable from '@/components/ReportTable';
import DateSelector from '@/components/DateSelector';
import LoadingSpinner from '@/components/LoadingSpinner';
import { getTodayDate, formatDate } from '@/lib/utils';

export default function ReportsPage() {
  const [selectedDate, setSelectedDate] = useState(getTodayDate());
  const [report, setReport] = useState<PriceChangeReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadReport(selectedDate);
  }, [selectedDate]);

  const loadReport = async (date: string) => {
    try {
      setLoading(true);
      setError(null);

      const reportData = await fetchPriceChanges(date);
      setReport(reportData);
    } catch (err: any) {
      console.error('Error loading report:', err);
      if (err.response?.status === 404) {
        setError('該日期沒有價格資料，請選擇其他日期');
      } else {
        setError('載入報告時發生錯誤，請稍後再試');
      }
      setReport(null);
    } finally {
      setLoading(false);
    }
  };

  const handleDateChange = (date: string) => {
    setSelectedDate(date);
  };

  return (
    <div>
      {/* Title */}
      <div className="mb-6">
        <h2 className="text-3xl font-bold text-gray-800">價格變動報告</h2>
        <p className="text-gray-600 mt-2">
          查看每日價格變動情況（僅顯示 MOMO、Coupang、SOGI）
        </p>
      </div>

      {/* Date Selector */}
      <DateSelector selectedDate={selectedDate} onDateChange={handleDateChange} />

      {/* Loading State */}
      {loading && <LoadingSpinner />}

      {/* Error State */}
      {!loading && error && (
        <div className="text-center py-12">
          <p className="text-red-600 text-lg mb-4">{error}</p>
          <button
            onClick={() => loadReport(selectedDate)}
            className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            重新載入
          </button>
        </div>
      )}

      {/* Report Table */}
      {!loading && !error && report && (
        <>
          <div className="mb-4 p-4 bg-white rounded-lg shadow">
            <p className="text-sm text-gray-600">
              比較日期: <span className="font-semibold">{formatDate(report.date)}</span>
              {report.previous_date && (
                <>
                  {' '}vs{' '}
                  <span className="font-semibold">{formatDate(report.previous_date)}</span>
                </>
              )}
            </p>
            <p className="text-sm text-gray-600 mt-1">
              共 {report.changes.length} 筆價格變動記錄
            </p>
          </div>

          <ReportTable changes={report.changes} />

          {/* Info Section */}
          <div className="mt-8 p-6 bg-yellow-50 rounded-lg">
            <h3 className="font-semibold text-lg mb-3">如何解讀報告:</h3>
            <ul className="list-disc list-inside space-y-2 text-sm text-gray-700">
              <li>
                <strong>綠色</strong>: 價格上升（相對於官方售價的比例增加）
              </li>
              <li>
                <strong>紅色</strong>: 價格下降（相對於官方售價的比例減少）
              </li>
              <li>
                <strong>灰色</strong>: 價格持平（相對於官方售價的比例不變）
              </li>
              <li>
                計算公式: (現價/官方售價) - (前一天價格/官方售價)
              </li>
              <li>
                顯示的百分比為相對於官方售價的變動幅度
              </li>
            </ul>
          </div>
        </>
      )}

      {/* No Data */}
      {!loading && !error && !report && (
        <div className="text-center py-12">
          <p className="text-gray-500 text-lg">請選擇日期查看價格變動報告</p>
        </div>
      )}
    </div>
  );
}
