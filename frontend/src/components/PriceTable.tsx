'use client';

import { ProductPriceComparison } from '@/types';
import { groupProductsByModel, formatPrice } from '@/lib/utils';
import PriceCell from './PriceCell';

interface PriceTableProps {
  data: ProductPriceComparison[];
}

export default function PriceTable({ data }: PriceTableProps) {
  if (!data || data.length === 0) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500 text-lg">尚無價格資料</p>
      </div>
    );
  }

  // Group products by model
  const groupedData = groupProductsByModel(data);
  const models = Object.keys(groupedData);

  // Get all retailers (assuming all products have same retailers)
  const retailers = ['MOMO', 'PChome', 'Coupang', 'SOGI'];

  // Get all capacities for each model
  const capacitiesByModel = models.reduce((acc, model) => {
    acc[model] = Array.from(
      new Set(groupedData[model].map(item => item.product.capacity))
    ).sort();
    return acc;
  }, {} as Record<string, string[]>);

  return (
    <div className="overflow-x-auto shadow-lg rounded-lg">
      <table className="price-table">
        <thead>
          <tr>
            <th className="min-w-[120px]">日期/零售商</th>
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
          <tr>
            <th>官方售價</th>
            {models.map(model =>
              capacitiesByModel[model].map(capacity => {
                const product = groupedData[model].find(
                  item => item.product.capacity === capacity
                );
                return (
                  <th key={`${model}-${capacity}-official`} className="text-center">
                    {product ? formatPrice(product.product.official_price) : '-'}
                  </th>
                );
              })
            )}
          </tr>
        </thead>
        <tbody>
          {retailers.map(retailer => (
            <tr key={retailer}>
              <td className="font-semibold bg-gray-100">{retailer}</td>
              {models.map(model =>
                capacitiesByModel[model].map(capacity => {
                  const product = groupedData[model].find(
                    item => item.product.capacity === capacity
                  );
                  const price = product?.prices.find(
                    p => p.retailer_name === retailer
                  );
                  const isLowest =
                    price?.price === product?.lowest_price &&
                    price?.retailer_name === product?.lowest_retailer;

                  return (
                    <PriceCell
                      key={`${model}-${capacity}-${retailer}`}
                      price={price}
                      isLowest={isLowest}
                    />
                  );
                })
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
