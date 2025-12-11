'use client';

import { PriceChange } from '@/types';
import {
  formatPrice,
  getPriceChangeClass,
  formatPercentage,
  groupProductsByModel,
} from '@/lib/utils';

interface ReportTableProps {
  changes: PriceChange[];
}

export default function ReportTable({ changes }: ReportTableProps) {
  if (!changes || changes.length === 0) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500 text-lg">尚無價格變動資料</p>
      </div>
    );
  }

  // Group by product
  const groupedChanges = groupProductsByModel(changes);
  const models = Object.keys(groupedChanges);

  // Get unique retailers from changes
  const retailers = Array.from(
    new Set(changes.map(c => c.retailer_name))
  ).sort();

  // Filter to only include MOMO, Coupang, SOGI as per requirements
  const filteredRetailers = retailers.filter(r =>
    ['MOMO', 'Coupang', 'SOGI'].includes(r)
  );

  // Get all capacities for each model
  const capacitiesByModel = models.reduce((acc, model) => {
    acc[model] = Array.from(
      new Set(groupedChanges[model].map(item => item.product.capacity))
    ).sort();
    return acc;
  }, {} as Record<string, string[]>);

  return (
    <div className="overflow-x-auto shadow-lg rounded-lg">
      <table className="price-table">
        <thead>
          <tr>
            <th className="min-w-[120px]">零售商</th>
            {models.map(model => (
              <th
                key={model}
                colSpan={capacitiesByModel[model].length}
                className="text-center border-l-2 border-gray-600"
              >
                {model}
              </th>
            ))}
          </tr>
          <tr>
            <th>容量</th>
            {models.map(model =>
              capacitiesByModel[model].map(capacity => (
                <th
                  key={`${model}-${capacity}`}
                  className="text-center min-w-[150px]"
                >
                  {capacity}
                </th>
              ))
            )}
          </tr>
        </thead>
        <tbody>
          {filteredRetailers.map(retailer => (
            <tr key={retailer}>
              <td className="font-semibold bg-gray-100">{retailer}</td>
              {models.map(model =>
                capacitiesByModel[model].map(capacity => {
                  const change = groupedChanges[model].find(
                    c =>
                      c.product.capacity === capacity &&
                      c.retailer_name === retailer
                  );

                  if (!change) {
                    return (
                      <td
                        key={`${model}-${capacity}-${retailer}`}
                        className="text-center"
                      >
                        <span className="text-gray-400">-</span>
                      </td>
                    );
                  }

                  const displayText =
                    change.status === '價平'
                      ? '價平'
                      : change.price_change_ratio
                      ? formatPercentage(change.price_change_ratio * 100)
                      : change.status;

                  return (
                    <td
                      key={`${model}-${capacity}-${retailer}`}
                      className={`text-center ${getPriceChangeClass(change.status)}`}
                    >
                      <div className="flex flex-col items-center gap-1 py-2">
                        <span className="font-semibold">{displayText}</span>
                        <span className="text-xs text-gray-600">
                          {formatPrice(change.current_price)}
                        </span>
                        {change.previous_price && (
                          <span className="text-xs text-gray-500">
                            前: {formatPrice(change.previous_price)}
                          </span>
                        )}
                      </div>
                    </td>
                  );
                })
              )}
            </tr>
          ))}
        </tbody>
      </table>

      {/* Legend */}
      <div className="mt-4 p-4 bg-gray-50 rounded-lg">
        <p className="text-sm font-semibold mb-2">圖例:</p>
        <div className="flex gap-4 text-sm">
          <div className="flex items-center gap-2">
            <span className="w-4 h-4 change-up rounded"></span>
            <span>價格上升</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-4 h-4 change-down rounded"></span>
            <span>價格下降</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-4 h-4 change-stable rounded"></span>
            <span>價格持平</span>
          </div>
        </div>
        <p className="text-xs text-gray-600 mt-2">
          公式: (現價/官方售價) - (前一天價格/官方售價)
        </p>
      </div>
    </div>
  );
}
