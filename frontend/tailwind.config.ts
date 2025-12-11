import type { Config } from 'tailwindcss'

const config: Config = {
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        'price-up': '#22c55e',      // Green for price increase
        'price-down': '#ef4444',    // Red for price decrease
        'price-stable': '#6b7280',  // Gray for stable
        'stock-available': '#3b82f6', // Blue for in stock
        'stock-preorder': '#eab308',  // Yellow for pre-order
        'stock-out': '#9ca3af',       // Gray for out of stock
      },
    },
  },
  plugins: [],
}
export default config
