# Docker Hub 部署指南

本文檔說明如何將 PriceComparer 推送到 Docker Hub 並部署到其他服務器。

## 📦 映像配置

當前配置的映像：
- **Backend**: `7411bu/pricecompare-backend:v0`
- **Frontend**: `7411bu/pricecompare-frontend:v0`
- **Database**: `postgres:15-alpine` (官方映像)
- **Redis**: `redis:7-alpine` (官方映像)

---

## 🚀 步驟 1: 推送映像到 Docker Hub

### 1.1 登入 Docker Hub

```bash
docker login

# 輸入您的 Docker Hub 憑證
Username: 7411bu
Password: ********
```

### 1.2 構建映像

```bash
# 構建所有自定義映像
docker-compose build

# 或分別構建
docker-compose build backend
docker-compose build frontend
```

### 1.3 推送映像

```bash
# 推送所有映像
docker-compose push

# 或分別推送
docker-compose push backend
docker-compose push frontend
```

### 1.4 驗證推送

訪問 Docker Hub 查看：
- https://hub.docker.com/r/7411bu/pricecompare-backend
- https://hub.docker.com/r/7411bu/pricecompare-frontend

---

## 🌐 步驟 2: 在其他服務器上部署

### 2.1 準備服務器

```bash
# 在目標服務器上安裝 Docker 和 Docker Compose
# Ubuntu/Debian 範例
sudo apt update
sudo apt install docker.io docker-compose -y

# 啟動 Docker
sudo systemctl start docker
sudo systemctl enable docker

# 將當前用戶加入 docker 組（避免 sudo）
sudo usermod -aG docker $USER
# 登出並重新登入使其生效
```

### 2.2 創建部署目錄

```bash
# 在服務器上創建專案目錄
mkdir -p ~/pricecompare
cd ~/pricecompare
```

### 2.3 複製配置文件

只需複製這些文件到服務器：

```bash
# 在本地執行（將文件傳輸到服務器）
scp docker-compose.yml user@server:/home/user/pricecompare/
scp -r backend/.env.example user@server:/home/user/pricecompare/backend/
scp -r frontend/.env.example user@server:/home/user/pricecompare/frontend/

# 或使用 git
git clone <your-repo> ~/pricecompare
```

### 2.4 創建生產環境配置

在服務器上創建 `.env` 文件：

```bash
# 創建根目錄 .env（可選）
cat > .env << 'EOF'
# 生產環境配置
COMPOSE_PROJECT_NAME=pricecompare
POSTGRES_PASSWORD=your_strong_password_here
EOF

# 或直接修改 docker-compose.yml 中的環境變數
```

### 2.5 拉取並啟動服務

```bash
cd ~/pricecompare

# 拉取最新映像
docker-compose pull

# 啟動服務
docker-compose up -d

# 查看狀態
docker-compose ps

# 查看日誌
docker-compose logs -f
```

---

## 🔄 步驟 3: 版本管理和更新

### 3.1 發布新版本

**在開發機器上**：

```bash
# 1. 修改版本號
# 編輯 docker-compose.yml
# 7411bu/pricecompare-backend:v0 -> v1

# 2. 構建新版本
docker-compose build

# 3. 推送新版本
docker-compose push

# 4. 可選：同時推送 latest 標籤
docker tag 7411bu/pricecompare-backend:v1 7411bu/pricecompare-backend:latest
docker push 7411bu/pricecompare-backend:latest
```

### 3.2 在服務器上更新

**在生產服務器上**：

```bash
# 1. 拉取最新映像
docker-compose pull

# 2. 停止舊容器
docker-compose down

# 3. 啟動新容器
docker-compose up -d

# 4. 驗證
docker-compose ps
docker-compose logs -f backend
```

### 3.3 滾動更新（零停機）

```bash
# 方法 1: 逐個服務更新
docker-compose up -d --no-deps --build backend
docker-compose up -d --no-deps --build frontend

# 方法 2: 使用 Docker Swarm（更高級）
# （需要額外配置）
```

---

## 📋 部署檢查清單

### 推送前檢查

- [ ] 已測試本地構建和運行
- [ ] 已登入 Docker Hub
- [ ] 已更新版本標籤
- [ ] 已構建所有映像
- [ ] 已推送到 Docker Hub
- [ ] 已在 Docker Hub 上驗證映像

### 部署前檢查

- [ ] 服務器已安裝 Docker 和 Docker Compose
- [ ] 已複製必要的配置文件
- [ ] 已設置生產環境變數
- [ ] 已配置防火牆規則（開放必要端口）
- [ ] 已設置 SSL/TLS（如果需要）

### 部署後檢查

- [ ] 所有容器正常運行（`docker-compose ps`）
- [ ] 健康檢查通過
- [ ] 前端可訪問（http://server-ip:3000）
- [ ] 後端 API 可訪問（http://server-ip:8000）
- [ ] 資料庫連接正常
- [ ] Redis 連接正常
- [ ] 日誌無錯誤

---

## 🔒 生產環境最佳實踐

### 1. 環境變數

**不要在 docker-compose.yml 中硬編碼敏感資訊**

創建 `.env` 文件：

```bash
# .env (生產環境)
POSTGRES_PASSWORD=strong_password_123
REDIS_PASSWORD=redis_password_456
SECRET_KEY=your-secret-key-here

# CORS 設置
BACKEND_CORS_ORIGINS=https://yourdomain.com

# 前端 API URL
NEXT_PUBLIC_API_URL=https://api.yourdomain.com
```

修改 `docker-compose.yml` 使用環境變數：

```yaml
environment:
  POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-postgres}
  # 其他配置...
```

### 2. 反向代理

使用 Nginx 作為反向代理：

```bash
# 安裝 Nginx
sudo apt install nginx -y

# 配置示例
sudo nano /etc/nginx/sites-available/pricecompare
```

**Nginx 配置**：

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    # 前端
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # 後端 API
    location /api {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 3. SSL/TLS

使用 Let's Encrypt 設置 HTTPS：

```bash
# 安裝 Certbot
sudo apt install certbot python3-certbot-nginx -y

# 獲取證書
sudo certbot --nginx -d yourdomain.com

# 自動續期
sudo systemctl enable certbot.timer
```

### 4. 資料備份

```bash
# 創建備份腳本
cat > backup.sh << 'EOF'
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups"

# 備份資料庫
docker exec pricecompare_db pg_dump -U postgres pricecompare > \
  $BACKUP_DIR/db_backup_$DATE.sql

# 壓縮
gzip $BACKUP_DIR/db_backup_$DATE.sql

# 刪除 30 天前的備份
find $BACKUP_DIR -name "db_backup_*.sql.gz" -mtime +30 -delete
EOF

chmod +x backup.sh

# 設置定時任務
crontab -e
# 添加：每天凌晨 3 點備份
0 3 * * * /home/user/pricecompare/backup.sh
```

---

## 📊 監控和日誌

### 查看日誌

```bash
# 所有服務日誌
docker-compose logs -f

# 特定服務
docker-compose logs -f backend
docker-compose logs -f frontend

# 最近 100 行
docker-compose logs --tail=100 backend

# 持續監控
watch -n 5 'docker-compose ps'
```

### 資源監控

```bash
# 查看容器資源使用
docker stats

# 查看磁碟使用
docker system df

# 清理未使用的資源
docker system prune -a
```

---

## 🔧 常見問題

### Q: 如何更新到新版本？

```bash
# 1. 在開發機器上
docker-compose build
docker-compose push

# 2. 在生產服務器上
docker-compose pull
docker-compose up -d
```

### Q: 如何回滾到舊版本？

```bash
# 1. 修改 docker-compose.yml 中的版本標籤
# v1 -> v0

# 2. 拉取舊版本
docker-compose pull

# 3. 重啟
docker-compose down
docker-compose up -d
```

### Q: 如何擴展服務？

```bash
# 使用 Docker Compose scale
docker-compose up -d --scale backend=3

# 需要配置負載均衡器（如 Nginx）
```

### Q: 資料會丟失嗎？

**不會**。只要 volume 存在，資料庫數據會保留：

```bash
# 查看 volumes
docker volume ls

# 備份 volume
docker run --rm -v pricecompare_postgres_data:/data -v $(pwd):/backup \
  alpine tar czf /backup/postgres_backup.tar.gz /data
```

---

## 📝 快速命令參考

### 本地開發

```bash
docker-compose build          # 構建映像
docker-compose up -d          # 啟動服務
docker-compose ps             # 查看狀態
docker-compose logs -f        # 查看日誌
docker-compose down           # 停止服務
```

### 推送到 Docker Hub

```bash
docker login                  # 登入
docker-compose build          # 構建
docker-compose push           # 推送
```

### 生產部署

```bash
docker-compose pull           # 拉取映像
docker-compose up -d          # 啟動服務
docker-compose ps             # 檢查狀態
docker-compose logs -f        # 監控日誌
```

### 維護

```bash
docker-compose restart        # 重啟服務
docker-compose down -v        # 停止並刪除 volumes
docker system prune -a        # 清理未使用資源
```

---

## 🎯 完整部署流程

### 本地 → Docker Hub → 生產服務器

```bash
# ===== 在本地開發機器 =====
# 1. 開發和測試
docker-compose up -d
# ... 開發和測試 ...

# 2. 構建和推送
docker-compose build
docker login
docker-compose push

# ===== 在生產服務器 =====
# 1. 準備環境
mkdir ~/pricecompare && cd ~/pricecompare
git clone <repo> .  # 或複製 docker-compose.yml

# 2. 配置環境變數
nano .env  # 設置生產環境變數

# 3. 部署
docker-compose pull
docker-compose up -d

# 4. 驗證
docker-compose ps
curl http://localhost:8000/health
curl http://localhost:3000

# 5. 監控
docker-compose logs -f
```

---

## 總結

**本地推送流程**：
```bash
docker login
docker-compose build
docker-compose push
```

**服務器部署流程**：
```bash
docker-compose pull
docker-compose up -d
```

就這麼簡單！ 🎉

需要更詳細的說明或遇到問題，請參考上述指南或查看日誌。
