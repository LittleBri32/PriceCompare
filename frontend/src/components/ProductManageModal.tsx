'use client';

import { useState, useMemo } from 'react';
import { Product } from '@/types';
import { createProduct, deleteProduct } from '@/lib/api';

interface ProductManageModalProps {
  products: Product[];
  isOpen: boolean;
  onClose: () => void;
  onProductsChange: () => void;
}

const CATEGORY_ORDER = ['iPhone', 'iPad', 'AirPods', 'Watch'];

const CATEGORY_OPTIONS = {
  iPhone: { capacities: ['128GB', '256GB', '512GB', '1TB', '2TB'] },
  iPad: { capacities: ['64GB', '128GB', '256GB', '512GB', '1TB', '2TB'] },
  AirPods: { capacities: ['標準', '主動降噪款'] },
  Watch: { capacities: ['40mm', '42mm', '44mm', '46mm', '49mm'] },
};

export default function ProductManageModal({
  products,
  isOpen,
  onClose,
  onProductsChange,
}: ProductManageModalProps) {
  const [showAddForm, setShowAddForm] = useState(false);
  const [newProduct, setNewProduct] = useState({
    category: 'iPhone',
    model: '',
    capacity: '256GB',
    official_price: 0,
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState<number | null>(null);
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

  const sortedCategories = useMemo(() => {
    return CATEGORY_ORDER.filter((cat) => productsByCategory[cat]?.length > 0);
  }, [productsByCategory]);

  const toggleExpand = (category: string) => {
    const newExpanded = new Set(expandedCategories);
    if (newExpanded.has(category)) {
      newExpanded.delete(category);
    } else {
      newExpanded.add(category);
    }
    setExpandedCategories(newExpanded);
  };

  const handleAddProduct = async () => {
    if (!newProduct.model || !newProduct.official_price) {
      alert('請填寫完整資訊');
      return;
    }

    setIsSubmitting(true);
    try {
      await createProduct(newProduct);
      setNewProduct({
        category: 'iPhone',
        model: '',
        capacity: '256GB',
        official_price: 0,
      });
      setShowAddForm(false);
      onProductsChange();
    } catch (err) {
      console.error('Error adding product:', err);
      alert('新增產品失敗');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDeleteProduct = async (id: number) => {
    setIsSubmitting(true);
    try {
      await deleteProduct(id);
      setDeleteConfirm(null);
      onProductsChange();
    } catch (err) {
      console.error('Error deleting product:', err);
      alert('刪除產品失敗');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleCategoryChange = (category: string) => {
    const capacities = CATEGORY_OPTIONS[category as keyof typeof CATEGORY_OPTIONS]?.capacities || [];
    setNewProduct({
      ...newProduct,
      category,
      capacity: capacities[0] || '',
    });
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-3xl max-h-[85vh] flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b">
          <h2 className="text-xl font-semibold text-gray-800">管理追蹤產品</h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 text-2xl leading-none"
          >
            &times;
          </button>
        </div>

        {/* Add Product Button */}
        <div className="px-6 py-3 border-b bg-gray-50">
          {!showAddForm ? (
            <button
              onClick={() => setShowAddForm(true)}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
            >
              + 新增產品
            </button>
          ) : (
            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    類別
                  </label>
                  <select
                    value={newProduct.category}
                    onChange={(e) => handleCategoryChange(e.target.value)}
                    className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  >
                    {CATEGORY_ORDER.map((cat) => (
                      <option key={cat} value={cat}>
                        {cat}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    容量/規格
                  </label>
                  <select
                    value={newProduct.capacity}
                    onChange={(e) =>
                      setNewProduct({ ...newProduct, capacity: e.target.value })
                    }
                    className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  >
                    {CATEGORY_OPTIONS[
                      newProduct.category as keyof typeof CATEGORY_OPTIONS
                    ]?.capacities.map((cap) => (
                      <option key={cap} value={cap}>
                        {cap}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    型號名稱
                  </label>
                  <input
                    type="text"
                    value={newProduct.model}
                    onChange={(e) =>
                      setNewProduct({ ...newProduct, model: e.target.value })
                    }
                    placeholder="例如: iPhone 17 Pro"
                    className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    官方售價 (TWD)
                  </label>
                  <input
                    type="number"
                    value={newProduct.official_price || ''}
                    onChange={(e) =>
                      setNewProduct({
                        ...newProduct,
                        official_price: parseInt(e.target.value) || 0,
                      })
                    }
                    placeholder="例如: 39900"
                    className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>
              <div className="flex gap-2">
                <button
                  onClick={handleAddProduct}
                  disabled={isSubmitting}
                  className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:bg-gray-400"
                >
                  {isSubmitting ? '新增中...' : '確認新增'}
                </button>
                <button
                  onClick={() => setShowAddForm(false)}
                  className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300"
                >
                  取消
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Product List */}
        <div className="flex-1 overflow-y-auto px-6 py-4">
          <p className="text-sm text-gray-500 mb-4">
            目前追蹤 {products.length} 款產品
          </p>

          {sortedCategories.map((category) => {
            const categoryProducts = productsByCategory[category] || [];
            const isExpanded = expandedCategories.has(category);

            return (
              <div key={category} className="mb-4">
                {/* Category Header */}
                <button
                  onClick={() => toggleExpand(category)}
                  className="flex items-center w-full py-2 text-left font-medium text-gray-700"
                >
                  <span className="mr-2 text-gray-400">
                    {isExpanded ? '▼' : '▶'}
                  </span>
                  {category} ({categoryProducts.length} 款)
                </button>

                {/* Products */}
                {isExpanded && (
                  <div className="ml-6 space-y-1">
                    {categoryProducts.map((product) => (
                      <div
                        key={product.id}
                        className="flex items-center justify-between py-2 px-3 hover:bg-gray-50 rounded"
                      >
                        <div className="flex-1">
                          <span className="text-gray-700">
                            {product.model} {product.capacity}
                          </span>
                          <span className="ml-2 text-sm text-gray-400">
                            NT${product.official_price.toLocaleString()}
                          </span>
                        </div>
                        {deleteConfirm === product.id ? (
                          <div className="flex gap-2">
                            <button
                              onClick={() => handleDeleteProduct(product.id)}
                              disabled={isSubmitting}
                              className="px-2 py-1 text-xs bg-red-600 text-white rounded hover:bg-red-700 disabled:bg-gray-400"
                            >
                              確認刪除
                            </button>
                            <button
                              onClick={() => setDeleteConfirm(null)}
                              className="px-2 py-1 text-xs bg-gray-200 text-gray-700 rounded hover:bg-gray-300"
                            >
                              取消
                            </button>
                          </div>
                        ) : (
                          <button
                            onClick={() => setDeleteConfirm(product.id)}
                            className="px-2 py-1 text-xs text-red-600 hover:bg-red-50 rounded"
                          >
                            刪除
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })}

          {products.length === 0 && (
            <p className="text-center text-gray-500 py-8">
              目前沒有追蹤任何產品，請點擊上方「新增產品」按鈕
            </p>
          )}
        </div>

        {/* Footer */}
        <div className="flex justify-end px-6 py-4 border-t bg-gray-50">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700"
          >
            關閉
          </button>
        </div>
      </div>
    </div>
  );
}
