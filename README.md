# PriceComparer

一個用於追蹤和比較台灣各大零售商 Apple 產品價格的系統。自動爬取 MOMO、PChome、Coupang、SOGI 的 Apple 產品價格（iPhone、iPad、AirPods、Apple Watch），提供價格比較表和每日價格變動報告。

## 系統特色

- 🤖 **自動化爬取**: 每日自動爬取各大零售商的 Apple 產品價格
- 📱 **多類別支援**: iPhone、iPad、AirPods、Apple Watch（45 個產品）
- 📊 **價格比較表**: 清晰展示所有型號和容量的當前價格
- 📈 **價格變動報告**: 每日價格變動追蹤，使用顏色標示漲跌
- 📦 **庫存狀態**: 即時追蹤現貨、預購、缺貨狀態（僅限 iPhone）
- 🎫 **特殊功能**（僅限 iPhone）:
  - MOMO 優惠券檢測（右下角顯示 "速" / "登記"）
  - Coupang 酷澎幣回饋資訊
  - 配件包含檢測
- 🚫 **智能過濾**:
  - 自動排除福利品（二手、展示機等）
  - 過濾經銷放盤（批發價）
  - 排除配件商品
- 💰 **最低價格標示**: 自動識別並標示最優惠的價格
- 🔍 **零售商特定搜尋邏輯**:
  - MOMO/PChome: 使用 "256G" 格式
  - Coupang/SOGI: 使用 "256GB" 格式
  - SOGI: 透過 Google 搜尋 "型號 + 手機王"

## 系統架構

```
┌─────────────────────────────────────────────────────────────┐
│                         使用者介面                            │
│                  (Next.js + TypeScript + Tailwind)          │
│          http://localhost:3000                              │
└────────────────┬────────────────────────────────────────────┘
                 │ HTTP/REST API
┌────────────────▼────────────────────────────────────────────┐
│                    FastAPI 後端                              │
│              http://localhost:8000                          │
│                                                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   Products   │  │    Prices    │  │   Reports    │      │
│  │     API      │  │     API      │  │     API      │      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘      │
│         │                  │                  │              │
│  ┌──────▼──────────────────▼──────────────────▼───────┐     │
│  │              Price Service                          │     │
│  │        (Price Comparison Logic)                     │     │
│  └──────┬──────────────────────────────────────────────┘     │
│         │                                                     │
│  ┌──────▼──────────────────────────────────┐                │
│  │        Scraper Service                   │                │
│  │  ┌────────┐ ┌────────┐ ┌────────┐      │                │
│  │  │  MOMO  │ │PChome  │ │Coupang │ ...  │                │
│  │  └────────┘ └────────┘ └────────┘      │                │
│  └──────────────────────────────────────────┘                │
│                                                              │
│  ┌──────────────────────────────────────────┐                │
│  │        APScheduler                        │                │
│  │    (Daily Automated Scraping)             │                │
│  └──────────────────────────────────────────┘                │
└────────────────┬──────────────┬──────────────────────────────┘
                 │              │
     ┌───────────▼──┐      ┌───▼──────┐
     │  PostgreSQL  │      │  Redis   │
     │   Database   │      │  Cache   │
     └──────────────┘      └──────────┘
```

## 快速開始

### 前置需求

- Docker Desktop 或 Docker Engine + Docker Compose
- Git

### 安裝步驟

1. **Clone 專案**
   ```bash
   git clone <repository-url>
   cd PriceCompare
   ```

2. **設定環境變數**
   ```bash
   # 後端環境變數
   cp backend/.env.example backend/.env

   # 前端環境變數
   cp frontend/.env.example frontend/.env
   ```

3. **啟動系統**
   ```bash
   docker-compose up --build
   ```

4. **存取服務**
   - 前端介面: http://localhost:3000
   - 後端 API: http://localhost:8000
   - API 文件: http://localhost:8000/docs

### 首次設定

系統啟動後，需要初始化資料庫並新增產品資料：

1. **新增零售商**（透過 API 或直接操作資料庫）
   ```bash
   curl -X POST http://localhost:8000/api/retailers \
     -H "Content-Type: application/json" \
     -d '{"name": "MOMO", "url": "https://www.momoshop.com.tw", "active": true}'
   ```

2. **新增產品**
   ```bash
   curl -X POST http://localhost:8000/api/products \
     -H "Content-Type: application/json" \
     -d '{"category": "iPhone", "model": "iPhone 17", "capacity": "256GB", "official_price": 29900}'
   ```

3. **觸發首次爬取**
   ```bash
   curl -X POST http://localhost:8000/api/prices/scrape/schedule
   ```

## 專案結構

```
PriceCompare/
├── backend/                  # FastAPI 後端
│   ├── app/
│   │   ├── main.py          # FastAPI 應用程式入口
│   │   ├── models.py        # SQLAlchemy 資料庫模型
│   │   ├── schemas.py       # Pydantic 驗證模型
│   │   ├── database.py      # 資料庫連接設定
│   │   ├── config.py        # 環境變數設定
│   │   ├── api/             # API 路由
│   │   │   ├── products.py  # 產品端點
│   │   │   ├── prices.py    # 價格端點
│   │   │   └── reports.py   # 報告端點
│   │   ├── scrapers/        # 網頁爬蟲
│   │   │   ├── base.py      # 基礎爬蟲類別
│   │   │   ├── momo.py      # MOMO 爬蟲
│   │   │   ├── pchome.py    # PChome 爬蟲
│   │   │   ├── coupang.py   # Coupang 爬蟲
│   │   │   └── sogi.py      # SOGI 爬蟲
│   │   ├── services/        # 業務邏輯服務
│   │   │   ├── price_service.py  # 價格比較邏輯
│   │   │   └── scheduler.py      # 排程服務
│   │   └── utils/           # 工具函數
│   │       └── helpers.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── frontend/                # Next.js 前端
│   ├── src/
│   │   ├── app/            # Next.js 13+ App Router
│   │   │   ├── layout.tsx  # 根布局
│   │   │   ├── page.tsx    # 首頁 - 價格總覽
│   │   │   └── reports/    # 價格變動報告頁
│   │   ├── components/     # React 元件
│   │   │   ├── PriceTable.tsx      # 價格比較表
│   │   │   ├── PriceCell.tsx       # 價格單元格
│   │   │   ├── ReportTable.tsx     # 價格變動表
│   │   │   ├── DateSelector.tsx    # 日期選擇器
│   │   │   └── LoadingSpinner.tsx  # 載入動畫
│   │   ├── lib/            # 工具函數庫
│   │   │   ├── api.ts      # API 客戶端
│   │   │   └── utils.ts    # 工具函數
│   │   └── types/          # TypeScript 型別定義
│   │       └── index.ts
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.ts
│   ├── Dockerfile
│   └── .env.example
├── docker-compose.yml      # Docker Compose 設定
├── .gitignore
├── PLAN.md                 # 實作計畫
├── CLAUDE.md               # Claude 專案說明
└── README.md               # 本文件
```

## API 文件

### Products API

- `GET /api/products` - 取得所有產品列表
- `POST /api/products` - 新增產品
- `GET /api/products/{id}` - 取得特定產品詳情

### Prices API

- `GET /api/prices/latest` - 取得所有產品的最新價格
- `GET /api/prices/history?product_id=X&days=7` - 取得歷史價格
- `POST /api/prices/scrape` - 手動觸發價格爬取
- `GET /api/prices/compare?target_date=YYYY-MM-DD` - 比較特定日期的價格

### Reports API

- `GET /api/reports/price-changes?target_date=YYYY-MM-DD` - 取得價格變動報告
- `GET /api/reports/best-prices?model=iPhone 17` - 取得最優惠價格
- `GET /api/reports/summary` - 取得系統統計摘要

## 技術棧

### 後端
- **FastAPI**: 現代化、高效能的 Python Web 框架
- **SQLAlchemy**: Python SQL 工具包和 ORM
- **PostgreSQL**: 關聯式資料庫
- **Redis**: 快取和速率限制
- **Playwright**: 網頁爬蟲框架
- **APScheduler**: 排程任務管理

### 前端
- **Next.js 14**: React 框架（使用 App Router）
- **TypeScript**: 型別安全的 JavaScript
- **Tailwind CSS**: 實用優先的 CSS 框架
- **Axios**: HTTP 客戶端

### 部署
- **Docker**: 容器化
- **Docker Compose**: 多容器編排

## 開發指南

### 本地開發（不使用 Docker）

#### 後端開發

```bash
cd backend

# 建立虛擬環境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安裝依賴
pip install -r requirements.txt

# 設定環境變數
cp .env.example .env
# 編輯 .env 設定本地資料庫連接

# 啟動開發伺服器
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端開發

```bash
cd frontend

# 安裝依賴
npm install

# 設定環境變數
cp .env.example .env.local

# 啟動開發伺服器
npm run dev
```

### 新增爬蟲

要新增新的零售商爬蟲，請按照以下步驟：

1. 在 `backend/app/scrapers/` 建立新檔案 `retailer_name.py`
2. 繼承 `BaseScraper` 類別
3. 實作 `build_search_url()` 和 `scrape_product()` 方法
4. 在 `ScraperService` 中註冊新爬蟲

範例：
```python
from .base import BaseScraper

class NewRetailerScraper(BaseScraper):
    def __init__(self):
        super().__init__("NewRetailer")
        self.base_url = "https://www.newretailer.com"

    def build_search_url(self, model: str, capacity: str) -> str:
        # 實作搜尋 URL 建構邏輯
        pass

    async def scrape_product(self, model: str, capacity: str) -> Dict:
        # 實作爬取邏輯
        pass
```

## 資料庫結構

### Products Table（產品表）
- `id`: 主鍵
- `category`: 類別（如 "iPhone"）
- `model`: 型號（如 "iPhone 17"）
- `capacity`: 容量（如 "256GB"）
- `official_price`: 官方售價
- `created_at`: 建立時間

### Retailers Table（零售商表）
- `id`: 主鍵
- `name`: 零售商名稱
- `url`: 零售商網址
- `active`: 是否啟用
- `created_at`: 建立時間

### Prices Table（價格表）
- `id`: 主鍵
- `product_id`: 產品 ID（外鍵）
- `retailer_id`: 零售商 ID（外鍵）
- `price`: 價格
- `stock_status`: 庫存狀態（現貨/預購/缺貨）
- `product_url`: 產品頁面連結
- `has_coupon`: 是否有優惠券（MOMO 專用）
- `cashback_note`: 回饋資訊（Coupang 專用）
- `includes_accessories`: 是否含配件
- `scraped_at`: 爬取時間

## 環境變數

### 後端 (backend/.env)
```
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/pricecompare
REDIS_URL=redis://localhost:6379
SCRAPING_SCHEDULE=0 2 * * *  # 每天凌晨 2 點執行
SCRAPING_DELAY=3  # 請求間隔秒數
LOG_LEVEL=INFO
```

### 前端 (frontend/.env.local)
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 常見問題

### Q: 爬蟲無法取得資料？
A: 請檢查：
1. 零售商網站結構是否變更
2. CSS 選擇器是否正確
3. 網路連線是否正常
4. 是否被網站限流（調整 SCRAPING_DELAY）

### Q: 資料庫連接錯誤？
A: 請確認：
1. PostgreSQL 容器是否正常運作
2. DATABASE_URL 設定是否正確
3. 連接埠 5432 是否被佔用

### Q: 前端無法載入資料？
A: 請檢查：
1. 後端 API 是否正常運作（訪問 http://localhost:8000/health）
2. NEXT_PUBLIC_API_URL 是否正確
3. CORS 設定是否正確

## 授權

MIT License

## 貢獻

歡迎提交 Issue 和 Pull Request！

## 聯絡資訊

如有問題或建議，請開啟 Issue 或聯絡專案維護者。
