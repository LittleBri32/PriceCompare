'use client';

import { useState, useMemo } from 'react';
import { Product } from '@/types';

interface ProductSelectModalProps {
  products: Product[];
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (selectedIds: number[]) => void;
  isLoading?: boolean;
}

const CATEGORY_ORDER = ['iPhone', 'iPad', 'AirPods', 'Watch'];

export default function ProductSelectModal({
  products,
  isOpen,
  onClose,
  onConfirm,
  isLoading = false,
}: ProductSelectModalProps) {
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());
  const [expandedCategories, setExpandedCategories] = useState<Set<string>>(
    new Set(CATEGORY_ORDER)
  );

  // Group products by category
  const productsByCategory = useMemo(() => {
    const grouped: Record<string, Product[]> = {};
    for (const product of products) {
      if (!grouped[product.category]) {
        grouped[product.category] = [];
      }
      grouped[product.category].push(product);
    }
    return grouped;
  }, [products]);

  // Sort categories by predefined order
  const sortedCategories = useMemo(() => {
    return CATEGORY_ORDER.filter((cat) => productsByCategory[cat]?.length > 0);
  }, [productsByCategory]);

  const toggleProduct = (id: number) => {
    const newSelected = new Set(selectedIds);
    if (newSelected.has(id)) {
      newSelected.delete(id);
    } else {
      newSelected.add(id);
    }
    setSelectedIds(newSelected);
  };

  const toggleCategory = (category: string) => {
    const categoryProducts = productsByCategory[category] || [];
    const categoryIds = categoryProducts.map((p) => p.id);
    const allSelected = categoryIds.every((id) => selectedIds.has(id));

    const newSelected = new Set(selectedIds);
    if (allSelected) {
      categoryIds.forEach((id) => newSelected.delete(id));
    } else {
      categoryIds.forEach((id) => newSelected.add(id));
    }
    setSelectedIds(newSelected);
  };

  const toggleAll = () => {
    if (selectedIds.size === products.length) {
      setSelectedIds(new Set());
    } else {
      setSelectedIds(new Set(products.map((p) => p.id)));
    }
  };

  const toggleExpand = (category: string) => {
    const newExpanded = new Set(expandedCategories);
    if (newExpanded.has(category)) {
      newExpanded.delete(category);
    } else {
      newExpanded.add(category);
    }
    setExpandedCategories(newExpanded);
  };

  const isCategoryAllSelected = (category: string) => {
    const categoryProducts = productsByCategory[category] || [];
    return categoryProducts.every((p) => selectedIds.has(p.id));
  };

  const isCategoryPartialSelected = (category: string) => {
    const categoryProducts = productsByCategory[category] || [];
    const selectedCount = categoryProducts.filter((p) => selectedIds.has(p.id)).length;
    return selectedCount > 0 && selectedCount < categoryProducts.length;
  };

  const handleConfirm = () => {
    onConfirm(Array.from(selectedIds));
  };

  const handleClose = () => {
    setSelectedIds(new Set());
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-2xl max-h-[80vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b">
          <h2 className="text-xl font-semibold text-gray-800">選擇要爬取的產品</h2>
          <button
            onClick={handleClose}
            className="text-gray-400 hover:text-gray-600 text-2xl leading-none"
          >
            &times;
          </button>
        </div>

        {/* Select All */}
        <div className="px-6 py-3 border-b bg-gray-50">
          <label className="flex items-center cursor-pointer">
            <input
              type="checkbox"
              checked={selectedIds.size === products.length && products.length > 0}
              onChange={toggleAll}
              className="w-5 h-5 text-blue-600 rounded focus:ring-blue-500"
            />
            <span className="ml-3 font-medium text-gray-700">
              全選所有產品 ({products.length} 款)
            </span>
          </label>
        </div>

        {/* Product List */}
        <div className="flex-1 overflow-y-auto px-6 py-4">
          {sortedCategories.map((category) => {
            const categoryProducts = productsByCategory[category] || [];
            const isExpanded = expandedCategories.has(category);
            const allSelected = isCategoryAllSelected(category);
            const partialSelected = isCategoryPartialSelected(category);

            return (
              <div key={category} className="mb-4">
                {/* Category Header */}
                <div className="flex items-center justify-between py-2">
                  <button
                    onClick={() => toggleExpand(category)}
                    className="flex items-center text-gray-700 font-medium"
                  >
                    <span className="mr-2 text-gray-400">
                      {isExpanded ? '▼' : '▶'}
                    </span>
                    {category} ({categoryProducts.length} 款)
                  </button>
                  <button
                    onClick={() => toggleCategory(category)}
                    className={`px-3 py-1 text-sm rounded ${
                      allSelected
                        ? 'bg-blue-100 text-blue-700'
                        : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                    }`}
                  >
                    {allSelected ? '取消全選' : '全選類別'}
                  </button>
                </div>

                {/* Products */}
                {isExpanded && (
                  <div className="ml-6 space-y-2">
                    {categoryProducts.map((product) => (
                      <label
                        key={product.id}
                        className="flex items-center cursor-pointer py-1 hover:bg-gray-50 rounded px-2"
                      >
                        <input
                          type="checkbox"
                          checked={selectedIds.has(product.id)}
                          onChange={() => toggleProduct(product.id)}
                          className="w-4 h-4 text-blue-600 rounded focus:ring-blue-500"
                        />
                        <span className="ml-3 text-gray-600">
                          {product.model} {product.capacity}
                        </span>
                        <span className="ml-auto text-sm text-gray-400">
                          NT${product.official_price.toLocaleString()}
                        </span>
                      </label>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-6 py-4 border-t bg-gray-50">
          <span className="text-gray-600">
            已選擇: <strong>{selectedIds.size}</strong> 款產品
          </span>
          <div className="flex gap-3">
            <button
              onClick={handleClose}
              className="px-4 py-2 text-gray-600 bg-white border border-gray-300 rounded-lg hover:bg-gray-50"
            >
              取消
            </button>
            <button
              onClick={handleConfirm}
              disabled={selectedIds.size === 0 || isLoading}
              className="px-4 py-2 text-white bg-green-600 rounded-lg hover:bg-green-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              {isLoading ? '爬取中...' : `開始爬取 (${selectedIds.size} 款)`}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
