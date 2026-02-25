'use client';

import { useState, useEffect } from 'react';
import { Retailer } from '@/types';

interface RetailerSelectModalProps {
  retailers: Retailer[];
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (selectedIds: number[]) => void;
}

const SOGI_NOTE = '僅支援 Apple 產品';

export default function RetailerSelectModal({
  retailers,
  isOpen,
  onClose,
  onConfirm,
}: RetailerSelectModalProps) {
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set());

  // 預設全選
  useEffect(() => {
    if (isOpen) {
      setSelectedIds(new Set(retailers.map((r) => r.id)));
    }
  }, [isOpen, retailers]);

  const toggleRetailer = (id: number) => {
    const next = new Set(selectedIds);
    if (next.has(id)) {
      next.delete(id);
    } else {
      next.add(id);
    }
    setSelectedIds(next);
  };

  const toggleAll = () => {
    if (selectedIds.size === retailers.length) {
      setSelectedIds(new Set());
    } else {
      setSelectedIds(new Set(retailers.map((r) => r.id)));
    }
  };

  const handleConfirm = () => {
    onConfirm(Array.from(selectedIds));
  };

  const handleClose = () => {
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-md flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b">
          <h2 className="text-xl font-semibold text-gray-800">選擇零售商</h2>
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
              checked={selectedIds.size === retailers.length && retailers.length > 0}
              onChange={toggleAll}
              className="w-5 h-5 text-blue-600 rounded focus:ring-blue-500"
            />
            <span className="ml-3 font-medium text-gray-700">全選（{retailers.length} 家）</span>
          </label>
        </div>

        {/* Retailer List */}
        <div className="px-6 py-4 space-y-3">
          {retailers.map((retailer) => (
            <label
              key={retailer.id}
              className="flex items-center cursor-pointer py-1 hover:bg-gray-50 rounded px-2"
            >
              <input
                type="checkbox"
                checked={selectedIds.has(retailer.id)}
                onChange={() => toggleRetailer(retailer.id)}
                className="w-5 h-5 text-blue-600 rounded focus:ring-blue-500"
              />
              <span className="ml-3 font-medium text-gray-700">{retailer.name}</span>
              {retailer.name === 'SOGI' && (
                <span className="ml-2 px-2 py-0.5 text-xs bg-yellow-100 text-yellow-700 rounded-full">
                  {SOGI_NOTE}
                </span>
              )}
            </label>
          ))}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-6 py-4 border-t bg-gray-50">
          <span className="text-gray-600">
            已選擇：<strong>{selectedIds.size}</strong> 家零售商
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
              disabled={selectedIds.size === 0}
              className="px-4 py-2 text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
            >
              下一步：選擇產品
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
