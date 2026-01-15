# 測試指南

本文檔說明如何運行和使用 PriceComparer 的測試套件。

## 快速開始

### 1. 安裝依賴

```bash
# 安裝生產依賴
pip install -r requirements.txt

# 安裝開發依賴（包括測試工具）
pip install -r requirements-dev.txt
```

### 2. 運行所有測試

```bash
# 使用 pytest
pytest

# 或使用 Makefile
make test
```

### 3. 運行特定測試

```bash
# 運行特定測試文件
pytest tests/test_api/test_products.py

# 運行特定測試類
pytest tests/test_api/test_products.py::TestProductsAPI

# 運行特定測試方法
pytest tests/test_api/test_products.py::TestProductsAPI::test_create_product_success
```

## 測試覆蓋率

### 生成覆蓋率報告

```bash
# HTML 報告（推薦）
make test-cov

# 報告會生成在 htmlcov/index.html
open htmlcov/index.html
```

### 查看終端覆蓋率

```bash
pytest --cov=app --cov-report=term-missing
```

## 測試結構

```
tests/
├── conftest.py              # 共享 fixtures
├── test_api/               # API 端點測試
│   ├── test_products.py    # 產品 API 測試
│   ├── test_prices.py      # 價格 API 測試
│   └── test_reports.py     # 報告 API 測試
├── test_services/          # 業務邏輯測試
│   └── test_price_service.py
└── test_core/              # 核心功能測試
    ├── test_exceptions.py  # 異常處理測試
    └── test_logging.py     # 日誌測試
```

## 測試 Fixtures

測試中可用的主要 fixtures（定義在 `conftest.py`）：

### 資料庫 Fixtures

- `db`: 測試資料庫 session（每個測試獨立）
- `client`: FastAPI 測試客戶端

### 資料 Fixtures

- `sample_product`: 單個測試產品
- `sample_retailer`: 單個測試零售商
- `sample_price`: 單個測試價格記錄
- `multiple_products`: 多個測試產品（包含不同類別）
- `multiple_retailers`: 多個測試零售商

### 使用範例

```python
def test_example(db: Session, sample_product: Product):
    # db 和 sample_product 會自動注入
    assert sample_product.id is not None
```

## 日誌和異常處理測試

### 測試日誌結構化

系統已配置結構化日誌，包含 request ID 追蹤：

```python
from app.core.logging import get_logger_with_context

logger = get_logger_with_context(request_id="test-123")
logger.info("Test message")
```

### 測試異常處理

所有 API 錯誤都返回統一的 JSON 格式：

```json
{
  "success": false,
  "error": {
    "message": "錯誤訊息",
    "type": "ExceptionType",
    "details": {},
    "request_id": "uuid-here"
  }
}
```

測試範例：

```python
def test_error_handling(client: TestClient):
    response = client.get("/api/products/99999")

    assert response.status_code == 404
    data = response.json()
    assert data["success"] is False
    assert "request_id" in data["error"]
```

## 持續整合配置

### GitHub Actions 範例

創建 `.github/workflows/test.yml`：

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    services:
      postgres:
        image: postgres:15-alpine
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: pricecompare_test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install -r requirements-dev.txt

    - name: Run tests
      run: pytest --cov=app --cov-report=xml

    - name: Upload coverage
      uses: codecov/codecov-action@v3
```

## 最佳實踐

### 1. 測試命名

- 測試函數以 `test_` 開頭
- 使用描述性名稱：`test_create_product_success`, `test_create_product_duplicate`

### 2. 測試組織

- 使用測試類組織相關測試：`class TestProductsAPI`
- 每個測試專注於單一功能

### 3. 資料隔離

- 每個測試使用獨立的資料庫
- 測試結束後自動清理

### 4. 斷言訊息

```python
# 好的做法
assert response.status_code == 200, f"Expected 200, got {response.status_code}"

# 更好的做法（使用 pytest 的詳細輸出）
assert response.status_code == 200
```

## 常見問題

### Q: 測試資料庫在哪裡？

A: 使用 SQLite in-memory 資料庫（`test.db`），測試完成後自動刪除。

### Q: 如何除錯失敗的測試？

```bash
# 顯示詳細輸出
pytest -vv

# 在第一個失敗處停止
pytest -x

# 進入 Python debugger
pytest --pdb
```

### Q: 測試太慢怎麼辦？

```bash
# 並行運行測試
pip install pytest-xdist
pytest -n auto
```

### Q: 如何測試需要瀏覽器的爬蟲？

爬蟲測試需要 Playwright。建議使用 mock 或單獨的整合測試：

```python
import pytest
from unittest.mock import AsyncMock

@pytest.mark.asyncio
async def test_scraper(mocker):
    mock_browser = AsyncMock()
    mocker.patch('app.scrapers.base.playwright.chromium.launch', return_value=mock_browser)
    # 測試邏輯
```

## 效能基準

預期測試執行時間：

- 單元測試：< 5 秒
- API 測試：< 30 秒
- 完整測試套件：< 1 分鐘

如果超過這些時間，考慮：
1. 使用更快的資料庫（SQLite in-memory）
2. 減少不必要的資料庫操作
3. 使用 mock 替代實際的外部調用

## 下一步

1. 設置 pre-commit hooks 自動運行測試
2. 配置 CI/CD 管道
3. 達到 80%+ 的測試覆蓋率
4. 增加整合測試和端對端測試
