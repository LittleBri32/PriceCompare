# 🚀 PriceComparer 新手上手指南

這份指南將帶你從零開始使用 PriceComparer 系統。

## 📋 前置需求

確保你已安裝：
- ✅ Docker Desktop (必須運行中)
- ✅ 終端機 (Terminal / iTerm / 命令提示字元)

## 🎯 第一步：啟動系統

### 1. 打開終端機

```bash
# 進入專案目錄
cd /Users/brianyin/Desktop/Project/SideProject/PriceCompare/PriceCompare
```

### 2. 啟動所有服務

```bash
# 一鍵啟動 (第一次會需要幾分鐘下載和建置)
docker-compose up -d

# 查看啟動狀態
docker-compose ps
```

**預期結果**：應該看到 4 個服務都是 `Up` 狀態
```
NAME                      STATUS
pricecompare_backend      Up
pricecompare_db           Up (healthy)
pricecompare_frontend     Up
pricecompare_redis        Up (healthy)
```

### 3. 檢查服務是否正常

```bash
# 檢查後端健康狀態
curl http://localhost:8000/health

# 應該返回: {"status":"healthy"}
```

---

## 🌐 第二步：訪問系統

系統啟動後，你可以訪問：

### 1. 前端網頁 (主要使用介面)
打開瀏覽器訪問：**http://localhost:3000**

這裡可以：
- 📊 查看所有產品的價格比較表
- 📈 查看價格變動報告
- 🔍 比較不同零售商的價格

### 2. 後端 API 文檔 (進階使用)
打開瀏覽器訪問：**http://localhost:8000/docs**

這是互動式 API 文檔，可以直接測試所有 API 功能。

---

## 📦 第三步：添加產品

系統需要先添加產品資料才能開始爬取價格。

### 方法 1: 使用 API 文檔介面 (推薦新手)

1. 打開 http://localhost:8000/docs
2. 找到 `POST /api/products`
3. 點擊 "Try it out"
4. 填入產品資訊，例如：

```json
{
  "category": "iPhone",
  "model": "iPhone 16 Pro",
  "capacity": "256GB",
  "official_price": 36900
}
```

5. 點擊 "Execute"

### 方法 2: 使用終端機命令

```bash
# 添加 iPhone
curl -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{
    "category": "iPhone",
    "model": "iPhone 16 Pro",
    "capacity": "256GB",
    "official_price": 36900
  }'

# 添加 iPad
curl -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{
    "category": "iPad",
    "model": "iPad Pro 13吋 (2024)",
    "capacity": "256GB",
    "official_price": 41900
  }'

# 添加 AirPods
curl -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{
    "category": "AirPods",
    "model": "AirPods Pro 2",
    "capacity": "標準",
    "official_price": 7490
  }'

# 添加 Apple Watch
curl -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{
    "category": "Watch",
    "model": "Series 10 GPS",
    "capacity": "42mm",
    "official_price": 12900
  }'
```

### 查看已添加的產品

```bash
# 查看所有產品
curl http://localhost:8000/api/products

# 或在瀏覽器打開
open http://localhost:8000/api/products
```

---

## 🕷️ 第四步：開始爬取價格

添加產品後，就可以開始爬取各大電商的價格了。

### 方法 1: 手動觸發爬蟲

```bash
# 爬取所有產品的價格
curl -X POST http://localhost:8000/api/prices/scrape
```

**注意**：爬蟲會需要幾分鐘時間，因為要訪問 4 個零售商網站。

### 方法 2: 使用 API 文檔介面

1. 打開 http://localhost:8000/docs
2. 找到 `POST /api/prices/scrape`
3. 點擊 "Try it out"
4. 點擊 "Execute"

### 查看爬蟲運行狀態

```bash
# 查看後端日誌 (即時顯示爬蟲進度)
docker-compose logs -f backend

# 看到類似訊息表示正在運行：
# INFO - Scraping product: iPhone 16 Pro 256GB
# INFO - Searching MOMO: https://...
# INFO - MOMO scraping result: {"price": 36900, ...}
```

按 `Ctrl+C` 停止查看日誌。

---

## 📊 第五步：查看結果

### 1. 前端網頁查看 (最直觀)

打開 http://localhost:3000

你會看到：
- **價格比較表**：所有產品在各零售商的價格
- **最低價標示**：自動標示每個產品的最低價
- **庫存狀態**：顯示現貨/預購/缺貨
- **特殊資訊**：優惠券、回饋等

### 2. API 查看價格

```bash
# 查看最新價格
curl http://localhost:8000/api/prices/latest

# 查看價格變動報告
curl http://localhost:8000/api/reports/price-changes?date=2026-01-12
```

---

## 🛠️ 常用命令速查

```bash
# 啟動系統
docker-compose up -d

# 停止系統
docker-compose down

# 查看服務狀態
docker-compose ps

# 查看日誌
docker-compose logs -f backend    # 後端日誌
docker-compose logs -f frontend   # 前端日誌
docker-compose logs -f            # 所有日誌

# 重啟某個服務
docker-compose restart backend

# 進入後端容器
docker exec -it pricecompare_backend bash

# 進入 PostgreSQL 資料庫
docker exec -it pricecompare_db psql -U postgres -d pricecompare
```

---

## 🎯 完整使用流程範例

讓我們從頭到尾跑一遍完整流程：

```bash
# 1. 啟動系統
cd /Users/brianyin/Desktop/Project/SideProject/PriceCompare/PriceCompare
docker-compose up -d

# 2. 等待服務啟動 (約 30 秒)
sleep 30

# 3. 檢查健康狀態
curl http://localhost:8000/health

# 4. 添加一個產品
curl -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{
    "category": "iPhone",
    "model": "iPhone 16 Pro",
    "capacity": "256GB",
    "official_price": 36900
  }'

# 5. 觸發爬蟲
curl -X POST http://localhost:8000/api/prices/scrape

# 6. 查看爬蟲進度 (即時日誌)
docker-compose logs -f backend

# 7. 等爬蟲完成後，查看結果
# 打開瀏覽器: http://localhost:3000
```

---

## ❓ 常見問題

### Q1: 啟動失敗，顯示 "port already in use"

**原因**：端口被占用

**解決方法**：
```bash
# 檢查哪個程式佔用端口
lsof -i :8000  # 後端
lsof -i :3000  # 前端

# 停止佔用的程式，或修改 docker-compose.yml 的端口映射
```

### Q2: 爬蟲沒有找到價格

**可能原因**：
1. 產品型號名稱與電商網站不完全一致
2. 產品缺貨或下架
3. 網站結構改變

**檢查方法**：
```bash
# 查看詳細日誌
docker-compose logs backend | grep -i "error\|warning"
```

### Q3: 前端顯示空白

**解決方法**：
```bash
# 重啟前端
docker-compose restart frontend

# 檢查前端日誌
docker-compose logs frontend
```

### Q4: 如何清空所有資料重新開始

```bash
# 停止並刪除所有資料
docker-compose down -v

# 重新啟動
docker-compose up -d
```

---

## 📚 進階學習

當你熟悉基本操作後，可以查看：

- **[CLAUDE.md](docs/CLAUDE.md)** - 詳細的系統架構和爬蟲邏輯
- **[CONFIGURATION.md](docs/CONFIGURATION.md)** - 完整的配置選項
- **[TESTING.md](docs/TESTING.md)** - 測試指南
- **[DOCKER_HUB_DEPLOYMENT.md](docs/DOCKER_HUB_DEPLOYMENT.md)** - 部署到生產環境

---

## 🆘 需要幫助？

如果遇到問題：

1. 查看日誌：`docker-compose logs -f backend`
2. 檢查服務狀態：`docker-compose ps`
3. 重啟服務：`docker-compose restart`
4. 查閱文檔：`docs/` 目錄中的詳細文檔

---

## ✨ 快速測試腳本

我幫你準備了一個測試腳本，一鍵完成所有設置：

```bash
#!/bin/bash
# 將以下內容保存為 test-system.sh

echo "🚀 PriceComparer 快速測試腳本"
echo ""

echo "步驟 1/5: 啟動系統..."
docker-compose up -d
sleep 30

echo "步驟 2/5: 檢查健康狀態..."
curl -s http://localhost:8000/health

echo ""
echo "步驟 3/5: 添加測試產品..."
curl -s -X POST http://localhost:8000/api/products \
  -H "Content-Type: application/json" \
  -d '{
    "category": "iPhone",
    "model": "iPhone 16 Pro",
    "capacity": "256GB",
    "official_price": 36900
  }' | python3 -m json.tool

echo ""
echo "步驟 4/5: 觸發價格爬取..."
curl -s -X POST http://localhost:8000/api/prices/scrape

echo ""
echo "步驟 5/5: 等待爬蟲完成 (約 2-3 分鐘)..."
sleep 180

echo ""
echo "✅ 測試完成！"
echo ""
echo "請打開瀏覽器訪問："
echo "  前端: http://localhost:3000"
echo "  API文檔: http://localhost:8000/docs"
echo ""
echo "查看爬蟲日誌："
echo "  docker-compose logs -f backend"
```

使用方法：
```bash
chmod +x test-system.sh
./test-system.sh
```

---

**祝你使用愉快！🎉**
