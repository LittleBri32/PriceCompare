# PriceComparer - Claude Context Document

這份文件提供 Claude 關於 PriceComparer 專案的完整上下文資訊，以便在未來的對話中能夠快速理解專案結構和設計決策。

## 專案概述

PriceComparer 是一個 Apple 產品價格比較系統，用於追蹤和比較台灣四大零售商（MOMO、PChome、Coupang、SOGI）的 Apple 產品價格。系統支援多種產品類別：iPhone、iPad、AirPods、Apple Watch。系統使用 FastAPI + PostgreSQL 作為後端，Next.js + TypeScript + Tailwind CSS 作為前端，並透過 Docker Compose 進行部署。

## 核心功能

1. **自動化價格爬取**
   - 使用 Playwright 進行網頁爬蟲
   - 每日自動執行（透過 APScheduler）
   - 支援手動觸發
   - 包含速率限制和錯誤處理

2. **價格比較表**
   - 顯示所有 Apple 產品型號的當前價格
   - 支援 4 種產品類別：iPhone、iPad、AirPods、Apple Watch
   - 自動標示最低價格
   - 顯示庫存狀態（現貨/預購/缺貨，僅限 iPhone）
   - 特殊資訊（僅限 iPhone）：MOMO 優惠券、Coupang 酷澎幣回饋、配件包含

3. **價格變動報告**
   - 每日價格變動追蹤
   - 計算公式：(現價/官方售價) - (前一天價格/官方售價)
   - 顏色標示：綠色（上升）、紅色（下降）、灰色（持平）
   - 僅顯示 MOMO、Coupang、SOGI 三家零售商

## 技術架構

### 後端架構
```
FastAPI Application
├── API Layer (api/)
│   ├── products.py - 產品管理 API
│   ├── prices.py - 價格查詢和爬取 API
│   └── reports.py - 報告生成 API
├── Business Logic (services/)
│   ├── price_service.py - 價格比較和分析邏輯
│   └── scheduler.py - 自動化排程服務
├── Data Access (models.py, database.py)
│   ├── Product - 產品資料模型
│   ├── Retailer - 零售商資料模型
│   └── Price - 價格歷史資料模型
└── Web Scraping (scrapers/)
    ├── base.py - 基礎爬蟲類別
    ├── momo.py - MOMO 爬蟲
    ├── pchome.py - PChome 爬蟲
    ├── coupang.py - Coupang 爬蟲
    └── sogi.py - SOGI 爬蟲
```

### 前端架構
```
Next.js Application (App Router)
├── app/
│   ├── layout.tsx - 根布局（導航列、頁尾）
│   ├── page.tsx - 首頁（價格總覽）
│   └── reports/page.tsx - 報告頁（價格變動）
├── components/
│   ├── PriceTable.tsx - 價格比較表格
│   ├── PriceCell.tsx - 單個價格單元格
│   ├── ReportTable.tsx - 價格變動報告表格
│   ├── DateSelector.tsx - 日期選擇器
│   └── LoadingSpinner.tsx - 載入動畫
├── lib/
│   ├── api.ts - API 客戶端（axios）
│   └── utils.ts - 工具函數（格式化、計算等）
└── types/
    └── index.ts - TypeScript 型別定義
```

### 資料庫設計

**Products Table**
- 儲存 Apple 產品資訊（型號、容量/規格、官方售價）
- **category**: 產品類別 (iPhone, iPad, AirPods, Watch)
- **model**: 產品型號（例如："iPhone 17 Pro", "iPad Air 7 (M3) 11吋"）
- **capacity**: 彈性欄位，根據產品類別有不同含義：
  - iPhone/iPad: 儲存容量（256GB, 512GB, 1TB, 2TB）
  - Watch: 螢幕尺寸（42mm, 46mm, 49mm）
  - AirPods: 版本類型（標準, 主動降噪款）
- **official_price**: 台灣官方售價（新台幣）
- 唯一約束：(category, model, capacity)

**Retailers Table**
- 儲存零售商資訊（名稱、網址、啟用狀態）
- 唯一約束：name

**Prices Table**
- 儲存歷史價格資料
- 包含：價格、庫存狀態、產品連結、優惠資訊
- 索引：(product_id, retailer_id, scraped_at) 用於快速查詢

## 重要設計決策

### 1. 爬蟲設計
- **使用 Playwright 而非 requests/BeautifulSoup**
  - 原因：處理動態載入的內容
  - 缺點：較慢且資源消耗較大
  - 備註：可根據實際網站結構調整

- **基礎爬蟲類別（BaseScraper）**
  - 提供通用功能：瀏覽器管理、速率限制、錯誤處理
  - 子類別只需實作特定的爬取邏輯

- **容量格式處理**
  - 不同零售商使用不同的容量格式：
    - **PChome & MOMO**: 通常使用 "256G" 而非 "256GB"
    - **Coupang & SOGI**: 通常使用 "256GB"
  - 爬蟲在建立搜尋查詢時需處理兩種格式

- **產品類別特定功能**
  - **庫存狀態偵測**（僅限 iPhone）：解析 現貨/預購/缺貨
  - **MOMO 優惠券偵測**（僅限 iPhone）：檢查商品頁面是否有優惠券
  - **Coupang 回饋偵測**（僅限 iPhone）：從詳情頁提取酷澎幣資訊
  - **商品連結**（所有類別）：必須捕獲直接商品頁面 URL

### 2. 查價規則與實作細節

#### 各零售商庫存偵測邏輯

**MOMO 庫存偵測**：
- 右下角顯示 "速" = 有貨（現貨）
- 右下角顯示 "登記" = 缺貨
- 只抓取有貨的價格
- 缺貨時仍然記錄 product_url

**PChome 庫存偵測**：
- 看是否可下拉選購來判斷庫存
- 可下拉 = 有貨
- 不可下拉 = 缺貨

**Coupang 庫存偵測**：
- 當搜不到產品 = 缺貨
- 搜得到產品 = 有貨

**SOGI 庫存偵測**：
- 使用 Google 搜尋 "型號 + 容量 + 手機王"
- 從 Google 結果中找到 sogi.com.tw 的產品頁面
- 訪問該頁面提取價格

#### 排除規則

1. **福利品排除**：
   - 關鍵字：福利品、二手、整新、展示機、Demo、refurbished、used、官翻、翻新
   - 所有零售商都需要檢查並排除福利品

2. **經銷放盤排除**：
   - 價格 >= 100,000 且 > 官方售價 * 3 = 經銷放盤
   - 這種賣場不針對真正的 C 端消費者
   - 需要在 service 層驗證並排除

3. **配件商品排除**：
   - 檢查標題是否包含型號
   - 排除手機殼、保護貼等配件

#### 產品別名處理

- iPad11 11吋（2025）= iPad A16
- 爬蟲可能需要嘗試多個名稱來找到產品
- 在搜尋時優先使用正式名稱

### 3. 價格變動計算
```python
# 公式：相對於官方售價的比例變化
current_ratio = current_price / official_price
previous_ratio = previous_price / official_price
change_ratio = current_ratio - previous_ratio

# 狀態判斷
if change_ratio > 0.001:
    status = "上升"  # 價格上漲
elif change_ratio < -0.001:
    status = "下降"  # 價格下跌
else:
    status = "價平"  # 價格持平
```

這個公式的優點是標準化了不同價位產品的價格變動，使得比較更有意義。

### 4. 前端狀態管理
- **不使用 Redux/Zustand**
  - 原因：應用相對簡單，使用 React hooks 即可
  - 所有狀態都是本地狀態（useState）
  - 資料透過 API 調用獲取，不需要全局狀態

### 5. API 設計
- **RESTful 風格**
  - GET 用於查詢
  - POST 用於新增和觸發操作
  - 清晰的路徑結構：/api/{resource}/{action}

### 6. Docker 部署
- **多容器架構**
  - db: PostgreSQL 資料庫
  - redis: 快取和速率限制
  - backend: FastAPI 應用
  - frontend: Next.js 應用
- **健康檢查**
  - 確保依賴服務準備就緒再啟動應用

## 常見開發任務

### 新增產品型號

iPhone 範例：
```bash
curl -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{
    "category": "iPhone",
    "model": "iPhone 17 Pro",
    "capacity": "256GB",
    "official_price": 39900
  }'
```

iPad 範例：
```bash
curl -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{
    "category": "iPad",
    "model": "iPad Pro 13吋 (2024)",
    "capacity": "512GB",
    "official_price": 52900
  }'
```

Apple Watch 範例：
```bash
curl -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{
    "category": "Watch",
    "model": "Series 11 Wi-Fi",
    "capacity": "46mm",
    "official_price": 13900
  }'
```

### 手動觸發價格爬取
```bash
curl -X POST http://localhost:8000/api/prices/scrape/schedule
```

### 調整爬蟲選擇器
1. 檢查目標網站的 HTML 結構
2. 更新對應爬蟲檔案中的 CSS 選擇器
3. 測試爬蟲是否正常運作

### 修改價格變動公式
編輯 `backend/app/services/price_service.py` 中的 `calculate_price_change()` 函數。

### 新增零售商
1. 在 `backend/app/scrapers/` 建立新的爬蟲類別
2. 在 `ScraperService.__init__()` 註冊新爬蟲
3. 透過 API 或資料庫新增零售商記錄

## 已知限制和未來改進

### 當前限制
1. **爬蟲穩定性**
   - 網站結構變更會導致爬蟲失效
   - 需要定期維護和更新選擇器

2. **效能**
   - Playwright 較慢，爬取大量產品需要時間
   - 考慮改用無頭瀏覽器或 API（如果可用）

3. **資料驗證**
   - 目前只有基本的價格驗證（< 2倍官方售價）
   - 可加強異常價格偵測

### 建議改進
1. **監控和告警**
   - 新增爬蟲失敗告警
   - 價格異常變動通知

2. **資料分析**
   - 價格趨勢預測
   - 最佳購買時機建議
   - 跨類別價格比較分析

3. **使用者功能**
   - 價格追蹤和提醒（LINE Bot 整合）
   - 收藏功能
   - 歷史價格圖表
   - 產品篩選器（依類別、價格範圍）

4. **效能優化**
   - Redis 快取優化
   - 資料庫查詢優化（特別是跨 45 個產品的查詢）
   - 前端資料分頁和虛擬滾動

5. **爬蟲增強**
   - 智能容量格式轉換（自動嘗試 256G 和 256GB）
   - 圖片和規格比較
   - 更準確的配件偵測

## 除錯指南

### 爬蟲問題
```python
# 在 scrapers/base.py 中啟用除錯模式
self.browser = await playwright.chromium.launch(
    headless=False,  # 顯示瀏覽器視窗
    slow_mo=1000     # 慢速執行以便觀察
)
```

### 資料庫查詢
```python
# 檢查最近的價格記錄
from sqlalchemy import func
latest_prices = db.query(Price).order_by(Price.scraped_at.desc()).limit(10).all()
for price in latest_prices:
    print(f"{price.product.model} - {price.retailer.name}: {price.price}")
```

### API 測試
使用 FastAPI 自動生成的文件：http://localhost:8000/docs

## 專案維護

### 定期檢查
- [ ] 每週檢查爬蟲是否正常運作
- [ ] 每月檢查資料庫大小和效能
- [ ] 每季更新依賴套件版本

### 備份策略
- PostgreSQL 資料庫定期備份
- 重要配置檔案版本控制

### 日誌監控
- 後端日誌：檢查 `backend` 容器日誌
- 錯誤追蹤：關注 ERROR 和 CRITICAL 級別日誌
- 爬蟲狀態：檢查每日爬取結果

## 聯絡資訊

如需協助或有問題，請參考：
- README.md - 基本使用說明
- PLAN.md - 詳細實作計畫
- API 文件 - http://localhost:8000/docs

---

最後更新：2025-12-12
版本：2.0.0 - 新增多類別產品支援（iPhone, iPad, AirPods, Watch）
