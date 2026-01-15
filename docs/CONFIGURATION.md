# 環境變數配置指南

本文檔說明 PriceComparer 專案的所有環境變數配置。

## 快速開始

### 1. 複製環境變數範例文件

```bash
# 根目錄（用於 Docker Compose）
cp .env.example .env

# 後端目錄（用於本地開發）
cp backend/.env.example backend/.env
```

### 2. 編輯 .env 文件

```bash
# 使用你喜歡的編輯器
nano .env
# 或
vim .env
# 或
code .env
```

### 3. 啟動服務

```bash
# 使用 Docker Compose
docker-compose up -d

# 或本地開發
cd backend
uvicorn app.main:app --reload
```

---

## 環境變數詳解

### 環境設定

```bash
# 環境類型：development, staging, production
ENVIRONMENT=development

# Docker Compose 專案名稱（影響容器和網路名稱）
COMPOSE_PROJECT_NAME=pricecompare

# 是否啟用除錯模式
DEBUG=false
```

**說明**:
- `ENVIRONMENT=production` 時會自動調整某些默認值（如關閉 RELOAD）
- `DEBUG=true` 會顯示更詳細的錯誤訊息和 SQL 查詢

---

### 資料庫配置

#### PostgreSQL

```bash
# 資料庫連接資訊
POSTGRES_HOST=db              # 主機名（Docker 使用服務名，本地使用 localhost）
POSTGRES_PORT=5432            # 端口
POSTGRES_DB=pricecompare      # 資料庫名稱
POSTGRES_USER=postgres        # 用戶名
POSTGRES_PASSWORD=postgres    # 密碼（生產環境務必修改！）

# 連接池設定
DB_POOL_SIZE=5               # 連接池大小
DB_MAX_OVERFLOW=10           # 最大溢出連接數
DB_ECHO=false                # 是否記錄 SQL 查詢（除錯用）
```

**最佳實踐**:
- 生產環境使用強密碼
- 根據負載調整連接池大小
- 開發時可設 `DB_ECHO=true` 查看 SQL 查詢

**連接池計算**:
```
最大連接數 = DB_POOL_SIZE + DB_MAX_OVERFLOW = 15
```

---

### Redis 配置

```bash
REDIS_HOST=redis             # Redis 主機
REDIS_PORT=6379              # Redis 端口
REDIS_PASSWORD=              # Redis 密碼（可選，生產建議設置）
REDIS_DB=0                   # Redis 資料庫編號（0-15）
REDIS_MAX_CONNECTIONS=10     # 最大連接數
```

**說明**:
- 留空 `REDIS_PASSWORD` 表示不使用密碼
- 不同環境可使用不同的 `REDIS_DB` 號碼隔離數據

---

### API 配置

```bash
# API 設定
API_V1_PREFIX=/api           # API 路徑前綴
PROJECT_NAME=PriceComparer   # 專案名稱（顯示在 API 文檔）
VERSION=2.1.0                # API 版本號
DESCRIPTION=Price comparison system for Apple products

# 服務器設定
HOST=0.0.0.0                 # 監聽地址（0.0.0.0 允許外部訪問）
PORT=8000                    # 後端端口
WORKERS=1                    # Worker 進程數（生產環境建議 2*CPU核心數）
RELOAD=true                  # 自動重載（僅開發環境）
```

**生產環境建議**:
```bash
WORKERS=4                    # 假設 2 核 CPU
RELOAD=false                 # 生產環境關閉自動重載
```

---

### 安全配置

```bash
# 密鑰（務必在生產環境更換！）
SECRET_KEY=change-me-in-production

# Token 過期時間
ACCESS_TOKEN_EXPIRE_MINUTES=1440    # 訪問 token（24小時）
REFRESH_TOKEN_EXPIRE_DAYS=7         # 刷新 token（7天）
```

**生成安全密鑰**:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

**範例輸出**:
```
kX9fJ3nR7qP2wM5vL8sT4hG6bN1dC0yZ
```

---

### CORS 配置

```bash
# 允許的跨域來源（逗號分隔）
BACKEND_CORS_ORIGINS=http://localhost:3000,http://frontend:3000
```

**範例配置**:

開發環境:
```bash
BACKEND_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

生產環境:
```bash
BACKEND_CORS_ORIGINS=https://pricecompare.com,https://www.pricecompare.com
```

多個域名:
```bash
BACKEND_CORS_ORIGINS=https://example.com,https://app.example.com,https://admin.example.com
```

---

### 爬蟲配置

```bash
# 爬蟲設定
SCRAPING_DELAY=3                   # 請求間隔（秒）
SCRAPING_TIMEOUT=30                # 請求超時（秒）
SCRAPING_MAX_RETRIES=3             # 最大重試次數
```

---

### 日誌配置

```bash
# 日誌級別：DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_LEVEL=INFO

# 日誌檔案設定
LOG_FILE_ENABLED=true              # 是否啟用檔案日誌
LOG_FILE_ROTATION=00:00            # 日誌輪替時間
LOG_FILE_RETENTION=30 days         # 日誌保留期限
```

**日誌級別說明**:
- `DEBUG` - 詳細除錯資訊（開發用）
- `INFO` - 一般資訊（推薦）
- `WARNING` - 警告訊息
- `ERROR` - 錯誤訊息
- `CRITICAL` - 嚴重錯誤

**環境建議**:
- 開發: `LOG_LEVEL=DEBUG`
- 測試: `LOG_LEVEL=INFO`
- 生產: `LOG_LEVEL=WARNING`

---

### 速率限制

```bash
RATE_LIMIT_ENABLED=true            # 啟用速率限制
RATE_LIMIT_PER_MINUTE=60           # 每分鐘最大請求數
```

**調整建議**:
- API 密集使用: `120`
- 一般使用: `60`
- 公開 API: `30`

---

### 監控配置（可選）

```bash
# Sentry 錯誤追蹤
SENTRY_DSN=                        # Sentry DSN（留空則不啟用）
SENTRY_ENVIRONMENT=development     # 環境標籤
SENTRY_TRACES_SAMPLE_RATE=0.1      # 效能追蹤採樣率（0.0-1.0）
```

**獲取 Sentry DSN**:
1. 註冊 [Sentry](https://sentry.io/)
2. 創建專案
3. 複製 DSN 到此處

---

### 功能開關

```bash
ENABLE_DOCS=true                   # 啟用 API 文檔（/docs）
```

**生產環境建議**:
```bash
ENABLE_DOCS=false                  # 生產環境可關閉文檔以提升安全性
```

---

### 前端配置

```bash
# Next.js 設定
FRONTEND_PORT=3000
NODE_ENV=development
NEXT_PUBLIC_API_URL=http://localhost:8000
```

**環境對應**:

開發環境:
```bash
NODE_ENV=development
NEXT_PUBLIC_API_URL=http://localhost:8000
```

生產環境:
```bash
NODE_ENV=production
NEXT_PUBLIC_API_URL=https://api.pricecompare.com
```

---

## 不同環境的配置範例

### 開發環境 (.env.development)

```bash
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG

POSTGRES_HOST=localhost
POSTGRES_PASSWORD=postgres

REDIS_HOST=localhost

BACKEND_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

ENABLE_DOCS=true
RELOAD=true
```

### 測試環境 (.env.testing)

```bash
ENVIRONMENT=testing
DEBUG=false
LOG_LEVEL=INFO

POSTGRES_HOST=test-db
POSTGRES_DB=pricecompare_test
POSTGRES_PASSWORD=test_password
```

### 生產環境 (.env.production)

```bash
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=WARNING

# 安全配置
POSTGRES_PASSWORD=<strong-password>
REDIS_PASSWORD=<strong-password>
SECRET_KEY=<generated-secret-key>

# 性能配置
WORKERS=4
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
REDIS_MAX_CONNECTIONS=20

# 功能配置
BACKEND_CORS_ORIGINS=https://pricecompare.com
ENABLE_DOCS=false
RELOAD=false

# 監控
SENTRY_DSN=https://xxx@sentry.io/xxx
SENTRY_ENVIRONMENT=production
```

---

## 安全最佳實踐

### 1. 不要提交 .env 到版本控制

確保 `.gitignore` 包含:
```
.env
.env.local
.env.*.local
backend/.env
frontend/.env.local
```

### 2. 使用強密碼

生產環境務必修改:
- `POSTGRES_PASSWORD`
- `REDIS_PASSWORD`
- `SECRET_KEY`

### 3. 最小權限原則

資料庫用戶只給予必要權限:
```sql
CREATE USER pricecompare WITH PASSWORD 'strong_password';
GRANT CONNECT ON DATABASE pricecompare TO pricecompare;
GRANT USAGE ON SCHEMA public TO pricecompare;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO pricecompare;
```

### 4. 使用環境變數注入

生產環境使用 Kubernetes Secrets 或 Docker Secrets，而非 .env 文件。

---

## 故障排除

### 問題：無法連接資料庫

檢查:
```bash
# 1. 確認資料庫正在運行
docker ps | grep postgres

# 2. 測試連接
docker exec -it pricecompare_db psql -U postgres -d pricecompare

# 3. 檢查環境變數
docker exec pricecompare_backend env | grep POSTGRES
```

### 問題：CORS 錯誤

確認 `BACKEND_CORS_ORIGINS` 包含前端 URL:
```bash
# 檢查當前設定
echo $BACKEND_CORS_ORIGINS

# 重啟服務
docker-compose restart backend
```

---

## 驗證配置

運行此腳本驗證配置是否正確:

```bash
#!/bin/bash
# validate-config.sh

echo "=== Validating Configuration ==="

# 檢查必要的環境變數
required_vars=(
  "POSTGRES_HOST"
  "POSTGRES_DB"
  "POSTGRES_USER"
  "POSTGRES_PASSWORD"
  "REDIS_HOST"
  "SECRET_KEY"
)

for var in "${required_vars[@]}"; do
  if [ -z "${!var}" ]; then
    echo "❌ Missing: $var"
  else
    echo "✅ Found: $var"
  fi
done

# 檢查密碼強度（生產環境）
if [ "$ENVIRONMENT" = "production" ]; then
  if [ "$SECRET_KEY" = "change-me-in-production" ]; then
    echo "⚠️  WARNING: Still using default SECRET_KEY!"
  fi
fi

echo "=== Validation Complete ==="
```

使用:
```bash
chmod +x validate-config.sh
source .env && ./validate-config.sh
```

---

## 參考資源

- [12-Factor App - Config](https://12factor.net/config)
- [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [Docker Compose Environment Variables](https://docs.docker.com/compose/environment-variables/)
- [Cron 格式](https://crontab.guru/)
