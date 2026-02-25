# 爬蟲邏輯說明文件

此文件記錄四個零售商爬蟲的詳細邏輯、差異與注意事項。

---

## 目錄

1. [共用過濾邏輯](#共用過濾邏輯)
2. [各零售商爬蟲](#各零售商爬蟲)
   - [MOMO](#momo)
   - [PChome](#pchome)
   - [Coupang](#coupang)
   - [SOGI](#sogi)
3. [特殊資訊偵測對照表](#特殊資訊偵測對照表)
4. [已知問題](#已知問題)

---

## 共用過濾邏輯

所有爬蟲在處理每筆搜尋結果時，都會依序套用以下過濾（來自 `utils/helpers.py`）：

| 步驟 | 函數 | 說明 |
|------|------|------|
| 1 | `validate_model_match()` | 精確型號匹配，防止「iPhone 17」誤匹配「iPhone 17 Pro」 |
| 2 | `validate_capacity_match()` | 容量匹配，處理 256GB / 256G / 256 等格式差異 |
| 3 | `is_accessory_product()` | 排除手機殼、保護貼、充電線等配件 |
| 4 | `is_refurbished_product()` | 排除福利品、展示機、整新機等 |
| 5 | 價格 > 100,000 | 跳過，視為經銷放盤（非 C 端商品） |

---

## 各零售商爬蟲

---

### MOMO

**檔案**：`momo.py`

#### 搜尋方式
- URL：`https://www.momoshop.com.tw/search/searchShop.jsp?keyword={query}&searchType=1`
- 容量格式轉換：`256GB → 256G`（`convert_capacity_format()` 處理）

#### 解析策略（雙重 Fallback）

**策略 1：JSON-LD 解析**
- 解析 `<script type="application/ld+json">` 標籤
- 結構可能是 `ItemList` 或 `mainEntity.itemListElement`
- 先移除控制字符（\x00-\x1f）再解析，避免 JSON parse 失敗

**策略 2（Fallback）：HTML 解析**
- 選擇器（依序嘗試）：`.searchPrdList > li`、`.listArea ul > li`、`#BodyBase li`、`div.searchPrdListArea ul li`
- 標題提取（依序 fallback）：`.prdName`、`a.goodsUrl[title]`、`img[alt]`

#### 庫存判斷

```
列表頁:
  .iconArea 內含 "速" → 現貨
  無 "速" 圖示 → 缺貨（預設）

內頁二次確認:
  "售完" 或 "補貨中" → 覆蓋為缺貨

JSON 模式:
  offers.availability != "https://schema.org/InStock" → 缺貨
  商品名稱含 "登記" → 缺貨
  內頁含 "登記"（且無"購買"） → 缺貨
```

#### URL 提取（三種方法依序嘗試）

1. 方法 A：`div.goodsUrl > a[href]`（新版結構）
2. 方法 B：`a.goodsUrl[href]`（舊版結構）
3. 方法 C：所有 `<a>` 中找 href 含 `goodsDetail` 且不含 `javascript`

#### 特殊資訊

- `has_coupon`：進內頁後執行 `detect_coupon()`
- `cashback_note`：HTML 模式偵測 "mo幣" 關鍵字；JSON 模式固定為 `None`（⚠️ 兩路徑行為不一致）
- `includes_accessories`：進內頁後執行 `detect_accessories()`

---

### PChome

**檔案**：`pchome.py`

#### 搜尋方式
- 使用**內部 JSON API**（非 HTML 爬蟲）
- URL：`https://ecshweb.pchome.com.tw/search/v3.3/all/results?q={query}&page=1&sort=sale/dc`
- 容量格式轉換：`256GB → 256G`
- 回傳 JSON，Playwright 抓取後若含 `<pre>` 標籤則先清理

#### 解析策略
- 直接解析 JSON 回應，取 `prods[]` 陣列（最多看前 15 筆）
- 商品 URL 組合：`https://24h.pchome.com.tw/prod/{Id}`
- 無需複雜的 HTML selector

#### 庫存判斷

```
API 層：
  qty <= 0 → 缺貨

內頁確認（button 狀態）：
  button / .o-btn / li.add_cart 含 "貨到通知" 或 "售完" → 缺貨
```

#### 特殊資訊

- `has_coupon`：固定 `False`（未實作偵測）
- `cashback_note`：固定 `None`（未實作偵測）
- `includes_accessories`：進內頁後執行 `detect_accessories()`

---

### Coupang

**檔案**：`coupang.py`

#### 搜尋方式
- URL：`https://tw.coupang.com/np/search?q={query}&channel=user`
- 容量格式：**保持原格式**（256GB 不轉換）

#### 解析策略
- 選擇器：`ul#productList > li`、`.search-product`（最多看前 10 筆）
- 標題：`.name`
- 價格：`strong.price-value`、`.sales-price`
- URL：`urljoin(base_url, a[href])`

#### 庫存判斷（⚠️ 特殊規則）

```
搜尋結果為空 → 直接回傳缺貨（不進內頁，Coupang 特定規則）

列表頁：
  .out-of-stock 元素存在 → 缺貨

內頁確認（只有「列表頁判斷有貨」才進內頁）：
  .prod-buy-btn 或 .prod-cart-btn 含 "貨到通知" → 缺貨
```

> **注意**：Coupang 缺貨時商品通常不出現在搜尋結果，所以「搜不到 = 缺貨」是可靠的業務規則。

#### 特殊資訊

- `has_coupon`：固定 `False`
- `cashback_note`（酷澎幣）：
  1. 先找 `.cash-back-rating` 元素文字
  2. Fallback：`extract_cashback()` 從全文提取
- `includes_accessories`：同時分析搜尋頁 + 內頁 HTML

---

### SOGI

**檔案**：`sogi.py`

#### 搜尋方式（三步驟）
- 容量格式：**保持原格式**（256GB 不轉換）

```
步驟 1: 進入品牌頁
  _get_brand_url(model) → sogi.com.tw/brands/apple

步驟 2: 在品牌頁找產品
  選擇器: div.mix-item
  標題: div.product-name 或 h3
  找到後取出產品頁連結

步驟 3: 進入產品詳情頁
  a[href*="/prices/"] 找容量對應的價格連結
  從連結文字中 regex 提取有效價格（排除容量數字，只取 > 1000 的數值）
```

#### 品牌對應表（`_get_brand_url()`）

| 關鍵字 | 品牌路徑 |
|--------|----------|
| iphone, ipad | apple |
| samsung, galaxy | samsung |
| pixel, google | google |
| sony, xperia | sony |
| asus, rog | asus |
| xiaomi, redmi | xiaomi |
| 其他 | /brands（根目錄） |

#### 庫存判斷

```
找不到容量對應的價格連結 → 缺貨
final_price == 0 → 缺貨
頁面含 "停產" 或 "暫無報價" → 缺貨
```

#### 特殊資訊

- `has_coupon`：固定 `False`
- `cashback_note`：固定 `None`
- `includes_accessories`：`detect_accessories(page_text)`
- `available_colors`（⚠️ **SOGI 獨有欄位**）：從 `div.section-color > a` 提取顏色列表，跳過「全部」選項

---

## 特殊資訊偵測對照表

| 零售商 | `has_coupon` | `cashback_note` | `includes_accessories` | `available_colors` |
|--------|:---:|:---:|:---:|:---:|
| MOMO | ✅ 偵測 | mo幣（HTML模式）| ✅ 偵測 | ✗ |
| PChome | ✗ 固定 False | ✗ 固定 None | ✅ 偵測 | ✗ |
| Coupang | ✗ 固定 False | ✅ 酷澎幣 | ✅ 偵測 | ✗ |
| SOGI | ✗ 固定 False | ✗ 固定 None | ✅ 偵測 | ✅ 偵測 |

---

## 已知問題

### 1. MOMO JSON/HTML 模式 cashback_note 不一致
- HTML 模式：偵測 "mo幣" 關鍵字，有值
- JSON 模式：固定回傳 `None`
- 影響：同一商品可能因解析路徑不同，有時有 mo幣資訊、有時沒有

### 2. SOGI `available_colors` 欄位多出
- SOGI 回傳 dict 多一個 `available_colors` key
- `price_service.py` 沒有預期此欄位，目前被靜默忽略
- 未來若要顯示顏色資訊需要同步更新 service 層

### 3. PChome 未偵測優惠券
- PChome 實際有折扣/優惠券機制，但目前 `has_coupon` 固定為 `False`

### 4. 爬蟲 HTTP 請求次數
| 零售商 | 最少請求數 | 最多請求數 |
|--------|-----------|-----------|
| MOMO | 1（搜尋頁，缺貨時） | 2（搜尋頁 + 內頁） |
| PChome | 1（API，缺貨時） | 2（API + 內頁） |
| Coupang | 1（搜尋頁，缺貨時） | 2（搜尋頁 + 內頁） |
| SOGI | 2（品牌頁 + 詳情頁） | 2（固定） |

---

*最後更新：2026-02-25*
