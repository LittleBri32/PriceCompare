# 📚 PriceComparer 文檔

本目錄包含專案的技術文檔。

## 🚀 快速開始

**新手入門** → 請先閱讀 [GET_STARTED.md](./GET_STARTED.md)

## 📖 文檔列表

### 開發文檔

| 文檔 | 說明 |
|------|------|
| **[GET_STARTED.md](./GET_STARTED.md)** | 快速開始指南 |
| **[TESTING.md](./TESTING.md)** | 測試套件使用說明 |

### 部署文檔

| 文檔 | 說明 |
|------|------|
| **[CONFIGURATION.md](./CONFIGURATION.md)** | 環境變數完整配置 |
| **[DOCKER_HUB_DEPLOYMENT.md](./DOCKER_HUB_DEPLOYMENT.md)** | Docker Hub 部署流程 |

## 🎯 使用場景

| 我想... | 查看 |
|--------|------|
| 快速啟動系統 | [GET_STARTED.md](./GET_STARTED.md) |
| 了解系統架構 | 根目錄的 [CLAUDE.md](../CLAUDE.md) |
| 配置環境變數 | [CONFIGURATION.md](./CONFIGURATION.md) |
| 部署到生產環境 | [DOCKER_HUB_DEPLOYMENT.md](./DOCKER_HUB_DEPLOYMENT.md) |
| 運行測試 | [TESTING.md](./TESTING.md) |

## 📁 專案結構

```
PriceCompare/
├── README.md                    # 專案介紹
├── CLAUDE.md                    # 架構設計與開發指南
├── docker-compose.yml           # Docker 配置
│
├── backend/                     # 後端 (FastAPI)
│   ├── app/                    # 應用程式碼
│   │   ├── models.py           # 資料模型
│   │   ├── seed_data.py        # 產品資料
│   │   ├── api/                # API 端點
│   │   └── scrapers/           # 爬蟲
│   └── tests/                  # 測試
│
├── frontend/                    # 前端 (Next.js)
│   └── src/
│
└── docs/                        # 文檔（本目錄）
    ├── README.md               # 本文件
    ├── GET_STARTED.md          # 快速開始指南
    ├── CONFIGURATION.md        # 配置指南
    ├── DOCKER_HUB_DEPLOYMENT.md # 部署指南
    └── TESTING.md              # 測試指南
```

---

**需要幫助？** 從 [GET_STARTED.md](./GET_STARTED.md) 開始
