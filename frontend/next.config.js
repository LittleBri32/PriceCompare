/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: 'http://backend-go:8080/api/:path*', // 修正：使用 Docker 服務名稱
      },
      {
        source: '/health',
        destination: 'http://backend-go:8080/health',
      },
    ]
  },
  env: {
    // 在 Tunnel 環境下，我們希望使用相對路徑，這樣瀏覽器就會對同一個網址發請求
    NEXT_PUBLIC_API_URL: '', 
  },
}

module.exports = nextConfig
