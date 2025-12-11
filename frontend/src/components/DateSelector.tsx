'use client';

import { useState } from 'react';
import { getTodayDate } from '@/lib/utils';

interface DateSelectorProps {
  selectedDate: string;
  onDateChange: (date: string) => void;
}

export default function DateSelector({
  selectedDate,
  onDateChange,
}: DateSelectorProps) {
  const [date, setDate] = useState(selectedDate);

  const handleDateChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newDate = e.target.value;
    setDate(newDate);
    onDateChange(newDate);
  };

  const handleToday = () => {
    const today = getTodayDate();
    setDate(today);
    onDateChange(today);
  };

  const handleYesterday = () => {
    const yesterday = new Date();
    yesterday.setDate(yesterday.getDate() - 1);
    const yesterdayStr = yesterday.toISOString().split('T')[0];
    setDate(yesterdayStr);
    onDateChange(yesterdayStr);
  };

  return (
    <div className="flex items-center gap-4 mb-6">
      <label htmlFor="date" className="font-semibold text-gray-700">
        選擇日期:
      </label>
      <input
        type="date"
        id="date"
        value={date}
        onChange={handleDateChange}
        max={getTodayDate()}
        className="px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
      />
      <button
        onClick={handleYesterday}
        className="px-4 py-2 bg-gray-200 hover:bg-gray-300 rounded-lg transition-colors"
      >
        昨天
      </button>
      <button
        onClick={handleToday}
        className="px-4 py-2 bg-blue-600 text-white hover:bg-blue-700 rounded-lg transition-colors"
      >
        今天
      </button>
    </div>
  );
}
