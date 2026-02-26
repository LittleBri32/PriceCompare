import { RetailerPrice } from '@/types';
import { formatPrice, getStockStatusClass, formatDateTime } from '@/lib/utils';

interface PriceCellProps {
  price: RetailerPrice | undefined;
  isLowest?: boolean;
}

export default function PriceCell({ price, isLowest }: PriceCellProps) {
  if (!price || !price.price) {
    return (
      <td className="price-cell">
        <span className="text-gray-400">-</span>
      </td>
    );
  }

  return (
    <td className={`price-cell ${isLowest ? 'lowest' : ''}`}>
      <div className="flex flex-col items-center gap-1">
        {/* Price */}
        <div className="flex items-center gap-2">
          {price.product_url ? (
            <a
              href={price.product_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-blue-600 hover:underline font-medium"
            >
              {formatPrice(price.price)}
            </a>
          ) : (
            <span className="font-medium">{formatPrice(price.price)}</span>
          )}
          {isLowest && (
            <span className="text-xs bg-green-600 text-white px-2 py-0.5 rounded">
              最低
            </span>
          )}
        </div>

        {/* Stock Status */}
        <span className={`badge ${getStockStatusClass(price.stock_status)}`}>
          {price.stock_status || '未知'}
        </span>

        {/* Additional Info */}
        <div className="flex flex-col gap-0.5 text-xs">
          {price.has_coupon && (
            <span className="text-orange-600">有優惠券</span>
          )}
          {price.cashback_note && (
            <span className="text-purple-600">{price.cashback_note}</span>
          )}
          {price.includes_accessories && (
            <span className="text-blue-600">含配件</span>
          )}
        </div>

        {/* Scraped Time */}
        {price.scraped_at && (
          <span className="text-xs text-gray-400">{formatDateTime(price.scraped_at)}</span>
        )}
      </div>
    </td>
  );
}
