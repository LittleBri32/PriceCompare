# PriceComparer 完整設定指南

這份文件將引導你完成 PriceComparer 系統的完整設定和初始化。

## 📋 前置需求

- Docker Desktop 或 Docker + Docker Compose
- Git
- 網路連線

## 🚀 步驟 1: 啟動系統

### 1.1 設定環境變數（如果需要自訂）

```bash
# 後端環境變數（可選）
cp backend/.env.example backend/.env

# 前端環境變數（可選）
cp frontend/.env.example frontend/.env
```

預設設定已足夠本地開發使用，如果需要可以修改資料庫連線、API URL 等。

### 1.2 啟動 Docker 容器

```bash
docker-compose up --build
```

這個命令會：
- 啟動 PostgreSQL 資料庫（連接埠 5432）
- 啟動 Redis 快取（連接埠 6379）
- 建置並啟動後端 API（連接埠 8000）
- 建置並啟動前端應用（連接埠 3000）

**首次啟動會比較久（約 5-10 分鐘），因為需要：**
- 下載 Docker 映像檔
- 安裝 Python 和 Node.js 依賴
- 安裝 Playwright Chromium 瀏覽器

### 1.3 驗證服務運行

在瀏覽器中開啟以下網址：

- **前端**: http://localhost:3000
- **後端 API 文件**: http://localhost:8000/docs
- **後端健康檢查**: http://localhost:8000/health

## 📊 步驟 2: 初始化資料庫

系統啟動後，需要新增初始資料（零售商和產品）。

### 方法 1: 使用資料庫初始化腳本（推薦）

在新的終端視窗中執行：

```bash
# 進入後端容器
docker-compose exec backend bash

# 執行初始化腳本
python app/seed_data.py

# 退出容器
exit
```

這個腳本會自動新增：
- 4 個零售商（MOMO、PChome、Coupang、SOGI）
- 45 個 Apple 產品：
  - 12 個 iPhone 產品（iPhone 17, Air, Pro, Pro Max）
  - 24 個 iPad 產品（iPad 11, iPad 10, Air 7, Pro）
  - 4 個 AirPods 產品（Pro 3, Pro 2, AirPods 4）
  - 5 個 Apple Watch 產品（Series 11, SE3, Ultra 3）

### 方法 2: 透過 API 手動新增

你也可以使用 API 文件介面（http://localhost:8000/docs）手動新增：

#### 新增零售商

```bash
curl -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{
    "name": "MOMO",
    "url": "https://www.momoshop.com.tw",
    "active": true
  }'
```

重複以上步驟新增其他零售商（PChome、Coupang、SOGI）。

#### 新增產品

```bash
curl -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{
    "category": "iPhone",
    "model": "iPhone 17",
    "capacity": "256GB",
    "official_price": 29900
  }'
```

重複以上步驟新增其他產品。

## 🕷️ 步驟 3: 測試和調整爬蟲

爬蟲中的 CSS 選擇器是範本，需要根據實際網站結構調整。

### 3.1 測試爬蟲

進入後端容器並執行測試腳本：

```bash
# 進入後端容器
docker-compose exec backend bash

# 執行爬蟲測試
python app/test_scrapers.py
```

測試腳本提供三個選項：
1. **測試所有爬蟲** - 快速測試 iPhone 15 256GB
2. **測試特定爬蟲** - 選擇單一零售商測試
3. **自訂測試** - 指定產品型號和容量

### 3.2 調整爬蟲選擇器

如果爬蟲無法取得資料，需要調整 CSS 選擇器：

1. **檢查網站結構**
   - 在瀏覽器中開啟零售商網站
   - 搜尋目標產品（例如：iPhone 17 256GB）
   - 按 F12 開啟開發者工具
   - 使用元素選擇器檢查價格、庫存狀態等元素

   **注意容量格式差異**：
   - PChome 和 MOMO 通常使用 "256G" 而非 "256GB"
   - Coupang 和 SOGI 通常使用 "256GB"
   - 如果搜尋不到結果，嘗試調整搜尋關鍵字的容量格式

2. **更新選擇器**

   以 MOMO 為例，編輯 `backend/app/scrapers/momo.py`：

   ```python
   # 找到這些行並更新選擇器
   price_elem = first_product.select_one('.price, .sale-price, .prdPrice')
   link_elem = first_product.select_one('a')
   ```

   根據實際網站的 CSS 類別名稱更新選擇器。

3. **重新測試**

   修改後重新執行測試腳本確認是否成功。

### 3.3 常見問題

**Q: 爬蟲返回 None 或空資料？**
- 檢查網站是否需要登入
- 檢查 CSS 選擇器是否正確
- 檢查網站是否使用動態載入（需要等待時間）
- 確認容量格式是否正確（256G vs 256GB）

**Q: 庫存狀態、優惠券、回饋資訊沒有抓到？**
- 這些功能僅針對 iPhone 產品
- iPad、AirPods、Watch 不會抓取這些資訊
- 確認在 iPhone 產品詳情頁有這些元素

**Q: 各零售商的庫存如何判斷？**
- **MOMO**: 右下角顯示 "速" = 有貨，"登記" = 缺貨
- **PChome**: 看是否可下拉選購
- **Coupang**: 搜不到產品 = 缺貨
- **SOGI**: 使用 Google 搜尋 "型號 + 手機王"

**Q: 如何排除福利品？**
- 系統會自動檢查標題中的關鍵字
- 福利品關鍵字：福利品、二手、整新、展示機、Demo、refurbished、used
- 如果發現福利品會自動跳過

**Q: 為什麼有些十幾萬的價格沒有被記錄？**
- 這些是經銷放盤（批發價），不是針對一般消費者
- 系統會自動過濾價格 >= 100,000 且遠高於官方售價的產品

**Q: 如何增加等待時間？**

編輯 `backend/app/scrapers/base.py`：

```python
# 在 fetch_page 方法中增加等待時間
await asyncio.sleep(2)  # 增加到 2 秒或更多
```

## 🔄 步驟 4: 執行首次價格爬取

調整好爬蟲後，執行首次價格爬取：

### 方法 1: 透過 API（推薦）

```bash
curl -X POST http://localhost:8000/api/prices/scrape/schedule
```

### 方法 2: 透過 API 文件介面

1. 開啟 http://localhost:8000/docs
2. 找到 `POST /api/prices/scrape/schedule`
3. 點擊 "Try it out"
4. 點擊 "Execute"

### 查看爬取結果

爬取完成後，可以：

1. **查看前端** - http://localhost:3000
   - 會顯示最新的價格比較表

2. **查看 API 回應** - http://localhost:8000/api/prices/latest
   - 返回 JSON 格式的最新價格資料

3. **查看容器日誌**
   ```bash
   docker-compose logs backend
   ```

## 📈 步驟 5: 設定自動化排程

系統預設每天凌晨 2 點自動執行價格爬取。

### 檢查排程設定

編輯 `backend/.env`：

```
SCRAPING_SCHEDULE=0 2 * * *  # 每天凌晨 2 點（cron 格式）
```

### Cron 格式說明

```
* * * * *
│ │ │ │ │
│ │ │ │ └─ 星期幾 (0-7, 0 和 7 都是星期日)
│ │ │ └─── 月份 (1-12)
│ │ └───── 日期 (1-31)
│ └─────── 小時 (0-23)
└───────── 分鐘 (0-59)
```

範例：
- `0 2 * * *` - 每天凌晨 2:00
- `0 */6 * * *` - 每 6 小時一次
- `30 8 * * *` - 每天早上 8:30

### 重新啟動以套用變更

```bash
docker-compose restart backend
```

## 🎨 步驟 6: 使用前端介面

### 價格總覽頁面

http://localhost:3000

功能：
- 查看所有產品的最新價格
- 最低價格會以綠色底色標示
- 顯示庫存狀態（現貨/預購/缺貨）
- 顯示 MOMO 優惠券和 Coupang 回饋資訊
- 點擊價格可直接前往該商品頁面

### 價格變動報告頁面

http://localhost:3000/reports

功能：
- 選擇日期查看當日價格變動
- 顏色標示：綠色（上升）、紅色（下降）、灰色（持平）
- 僅顯示 MOMO、Coupang、SOGI 三家零售商
- 顯示價格變動百分比

## 🛠️ 常見操作

### 查看運行中的容器

```bash
docker-compose ps
```

### 查看容器日誌

```bash
# 查看所有容器
docker-compose logs

# 查看特定容器
docker-compose logs backend
docker-compose logs frontend

# 持續追蹤日誌
docker-compose logs -f backend
```

### 重新啟動服務

```bash
# 重新啟動所有服務
docker-compose restart

# 重新啟動特定服務
docker-compose restart backend
```

### 停止服務

```bash
# 停止所有容器
docker-compose down

# 停止並刪除 volume（會清除資料庫資料）
docker-compose down -v
```

### 進入容器執行命令

```bash
# 進入後端容器
docker-compose exec backend bash

# 進入前端容器
docker-compose exec frontend sh

# 進入資料庫容器
docker-compose exec db psql -U postgres -d pricecompare
```

### 清理並重新建置

```bash
# 停止並清除所有容器
docker-compose down

# 清除映像檔
docker-compose down --rmi all

# 重新建置並啟動
docker-compose up --build
```

## 📊 資料庫管理

### 連接到資料庫

```bash
docker-compose exec db psql -U postgres -d pricecompare
```

### 常用 SQL 查詢

```sql
-- 查看所有產品
SELECT * FROM products;

-- 查看所有零售商
SELECT * FROM retailers;

-- 查看最近的價格記錄
SELECT p.*, pr.model, r.name
FROM prices p
JOIN products pr ON p.product_id = pr.id
JOIN retailers r ON p.retailer_id = r.id
ORDER BY p.scraped_at DESC
LIMIT 10;

-- 查看特定產品的價格歷史
SELECT r.name, p.price, p.stock_status, p.scraped_at
FROM prices p
JOIN retailers r ON p.retailer_id = r.id
WHERE p.product_id = 1
ORDER BY p.scraped_at DESC;
```

## 🔧 疑難排解

### 問題：容器無法啟動

**解決方案：**
```bash
# 檢查連接埠是否被佔用
lsof -i :3000  # 前端
lsof -i :8000  # 後端
lsof -i :5432  # PostgreSQL

# 停止佔用的程序或修改 docker-compose.yml 中的連接埠
```

### 問題：資料庫連接錯誤

**解決方案：**
```bash
# 檢查資料庫容器狀態
docker-compose ps db

# 查看資料庫日誌
docker-compose logs db

# 重新啟動資料庫
docker-compose restart db
```

### 問題：爬蟲無法取得資料

**解決方案：**
1. 檢查網站結構是否變更
2. 更新 CSS 選擇器
3. 增加等待時間
4. 檢查網路連線
5. 查看後端日誌：`docker-compose logs backend`

### 問題：前端顯示空白或錯誤

**解決方案：**
```bash
# 檢查前端容器日誌
docker-compose logs frontend

# 檢查 API 是否正常
curl http://localhost:8000/health

# 重新建置前端
docker-compose up --build frontend
```

## 📚 進階配置

### 修改爬取頻率

編輯 `backend/.env`：

```
# 每 6 小時爬取一次
SCRAPING_SCHEDULE=0 */6 * * *

# 每週一到週五早上 9 點
SCRAPING_SCHEDULE=0 9 * * 1-5
```

### 調整爬取速度

編輯 `backend/.env`：

```
# 增加請求間隔（避免被限流）
SCRAPING_DELAY=5  # 5 秒
```

### 新增更多產品

編輯 `backend/app/seed_data.py`，在 `products_data` 列表中新增：

```python
# iPhone 範例
{"category": "iPhone", "model": "iPhone 16", "capacity": "128GB", "official_price": 27900},

# iPad 範例
{"category": "iPad", "model": "iPad mini 7", "capacity": "128GB", "official_price": 16900},

# AirPods 範例
{"category": "AirPods", "model": "AirPods Max", "capacity": "標準", "official_price": 19900},

# Watch 範例
{"category": "Watch", "model": "Ultra 2 LTE", "capacity": "49mm", "official_price": 26900},
```

然後重新執行：

```bash
docker-compose exec backend python app/seed_data.py
```

## ✅ 確認清單

- [ ] Docker 容器全部啟動成功
- [ ] 可以訪問前端（http://localhost:3000）
- [ ] 可以訪問 API 文件（http://localhost:8000/docs）
- [ ] 資料庫已初始化（零售商和產品已新增）
- [ ] 爬蟲測試成功（至少一個零售商可以取得價格）
- [ ] 執行過首次價格爬取
- [ ] 前端可以顯示價格資料
- [ ] 價格變動報告頁面正常運作

## 🎉 完成！

恭喜！你的 PriceComparer 系統已經完全設定完成。

接下來你可以：
1. 根據實際需求調整爬蟲選擇器
2. 新增更多產品型號
3. 自訂排程時間
4. 部署到生產環境

如有任何問題，請參考：
- `README.md` - 基本使用說明
- `PLAN.md` - 詳細實作計畫
- `CLAUDE.md` - 專案技術文件
- API 文件 - http://localhost:8000/docs




## Test
   docker-compose restart backend
   docker-compose exec backend bash
   python test_scrapers.py