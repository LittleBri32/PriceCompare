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

  const groupedData = groupProductsByModel(data);
  const models = Object.keys(groupedData);
  const retailers = ['PChome', 'MOMO', 'Coupang', 'SOGI'];

  const parseCapacity = (capacity: string): number => {
    const value = parseInt(capacity.replace(/[^0-9]/g, ''));
    if (capacity.toUpperCase().includes('TB')) {
      return value * 1024;
    }
    return value;
  };

  return (
    <div className="overflow-x-auto shadow-lg rounded-lg">
      <table className="price-table w-full">
        <thead>
          <tr>
            <th className="min-w-[150px] text-left">型號</th>
            <th className="min-w-[100px] text-left">容量</th>
            <th className="min-w-[120px] text-right">官方售價</th>
            {retailers.map(retailer => (
              <th key={retailer} className="min-w-[150px] text-center">{retailer}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {models.map(model => {
            const capacities = Array.from(new Set(groupedData[model].map(item => item.product.capacity)))
              .sort((a, b) => parseCapacity(a) - parseCapacity(b));
            const modelRowSpan = capacities.length;

            return capacities.map((capacity, capacityIndex) => {
              const productComparison = groupedData[model].find(item => item.product.capacity === capacity);

              if (!productComparison) {
                return null;
              }

              const { product, lowest_price } = productComparison;

              return (
                <tr key={`${model}-${capacity}`}>
                  {capacityIndex === 0 && (
                    <td rowSpan={modelRowSpan} className="font-semibold align-middle bg-gray-50">
                      {model}
                    </td>
                  )}
                  <td className="font-medium text-gray-700">{capacity}</td>
                  <td className="text-right text-gray-600">{formatPrice(product.official_price)}</td>
                  {retailers.map(retailer => {
                    const priceInfo = productComparison.prices?.find(p => p.retailer_name === retailer);
                    const isLowest = priceInfo?.price != null && priceInfo.price === lowest_price;

                    return (
                        <PriceCell
                            key={`${model}-${capacity}-${retailer}`}
                            price={priceInfo}
                            isLowest={isLowest}
                        />
                    );
                  })}
                </tr>
              );
            });
          })}
        </tbody>
      </table>
    </div>
  );
}

