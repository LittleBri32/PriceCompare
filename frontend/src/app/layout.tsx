import type { Metadata } from 'next';
import Link from 'next/link';
import './globals.css';

export const metadata: Metadata = {
  title: 'PriceComparer - iPhone 價格比較',
  description: 'iPhone 價格比較系統 - 追蹤 MOMO、PChome、Coupang、SOGI 的 iPhone 價格',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="zh-TW">
      <body>
        <div className="min-h-screen flex flex-col">
          {/* Header */}
          <header className="bg-gray-800 text-white shadow-lg">
            <div className="container mx-auto px-4 py-4">
              <div className="flex items-center justify-between">
                <Link href="/" className="flex items-center">
                  <h1 className="text-2xl font-bold">PriceComparer</h1>
                  <span className="ml-2 text-sm text-gray-300">iPhone 價格比較</span>
                </Link>
                <nav>
                  <ul className="flex gap-6">
                    <li>
                      <Link
                        href="/"
                        className="hover:text-blue-400 transition-colors"
                      >
                        價格總覽
                      </Link>
                    </li>
                    <li>
                      <Link
                        href="/reports"
                        className="hover:text-blue-400 transition-colors"
                      >
                        價格變動報告
                      </Link>
                    </li>
                  </ul>
                </nav>
              </div>
            </div>
          </header>

          {/* Main Content */}
          <main className="flex-1 container mx-auto px-4 py-8">
            {children}
          </main>

          {/* Footer */}
          <footer className="bg-gray-800 text-white py-4 mt-8">
            <div className="container mx-auto px-4 text-center">
              <p className="text-sm text-gray-400">
                &copy; 2025 PriceComparer. All rights reserved.
              </p>
            </div>
          </footer>
        </div>
      </body>
    </html>
  );
}
