**語言：** [English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-Hant.md) | [日本語](README.ja.md)

# Tibo Reset Radar

<img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+"> <img src="https://img.shields.io/badge/dependencies-zero-brightgreen" alt="Zero dependencies"> <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License"> <img src="https://img.shields.io/badge/site-reset.dreamnight.net.cn-59AAA5" alt="Site">

一個第三方儀表板與統計預測工具，用於追蹤 Tibo（[Thibault Sottiaux](https://x.com/thsottiaux)，OpenAI Codex 產品負責人）公開宣布的 Codex 額度重置。專案讀取彙整其公開 X 貼文的第三方頁面，分類重置事件，並估計下一次額度重置的機率與時間視窗。它不是 OpenAI 的產品，與 OpenAI 沒有關聯。

生產站點：<https://reset.dreamnight.net.cn>（2026-12-20 請求回傳 HTTP 200）。

<img src="docs/screenshots/dndl4/tibo-1440.png" alt="Tibo Reset Radar 1440 px 儀表板：ink 頂欄、90 天統計、下次重置預測與目前狀態面板" width="100%">

*1440 px 儀表板（DNDL 4.0 建置）。頁首顯示資料來源狀態與重新整理按鈕；預測面板與目前狀態並列，並保留信心標籤。*

## 功能

| 功能 | 行為 |
| --- | --- |
| 來源擷取 | 讀取第三方頁面 AIHOT · Tibo Reset Monitor。本機模式由背景工作每 5 分鐘輪詢；生產環境（Vercel）依需求擷取，單一實例快取 5 分鐘，並搭配邊緣快取（見[更新與快取行為](#更新與快取行為)）。 |
| 事件分類 | 依日期區分 `quota_reset`、`reset_card` 以及來源標註的推論事件 `inferred_reset` / `inferred_card`。推論事件不計入已確認重置樣本。 |
| 機率預測 | 以已確認重置間隔的對數常態擬合，給出 24 小時、48 小時、72 小時與 7 天內發生下一次重置的條件機率。 |
| 視窗預測 | 將預測日期收斂到台北時間視窗（美國日光節約時間期間為 07:30–12:30，其餘時間為 08:30–13:30）；若來源已公布尚未生效的視窗，則直接使用該視窗。 |
| 留出評估 | `tools/evaluate_forecast.py` 依時間順序重播預測器，輸出樣本數、經驗基準、Brier 與 MAE 分數以及 bootstrap 區間。內建快照樣本少於 30 筆，數值僅供描述，不構成準確率聲明。 |
| 儀表板 | 靜態前端，顯示預測、目前狀態、90 天統計、30 天時間軸、來源事件日誌與原始貼文連結。 |
| 極簡執行 | 僅依賴 Python 3.11+ 標準函式庫；前端為原生 HTML/CSS/JS，無建置步驟、無第三方套件。 |

## 資料來源

資料來自第三方彙整頁面 **AIHOT · Tibo Reset Monitor**（<https://aihot.news/codex-reset>）。該頁每 10 分鐘更新，彙整 Tibo 的公開 X 貼文、推論的台北時間生效視窗、適用對象以及歷史日曆。

- 不需要 X API Token，不擷取 X，不登入。
- 單次擷取回傳約 90 天的歷史事件及按日事件類型；模型讀取 feed 中最多 120 天的歷史。
- 該頁面為第三方頁面，不是 OpenAI 官方頁面；以 Tibo 的公開表述為準。

## 快速開始

需要 Python 3.11+，無第三方依賴。

```bash
# 啟動本機服務（預設 http://127.0.0.1:8787）
python -m app.main

# 輪詢一次並列印預測摘要
python -m app.main --once

# 離線：使用本機快取輸出預測
python -m app.main --predict

# 指定連接埠
python -m app.main --port 9000

# 執行測試
python -m unittest discover -s tests -v

# 以內建快照重現滾動評估
python tools/evaluate_forecast.py
```

Windows 可執行 `run.bat`，macOS / Linux 可執行 `./run.sh`，然後開啟 <http://127.0.0.1:8787>。

測試套件包含 33 個使用內建 fixture 的標準函式庫測試，不存取線上來源。

## 專案結構

```
tibo/
├── app/
│   ├── main.py       # 本機入口：設定、啟動服務 / 單次輪詢 / 離線預測
│   ├── server.py     # 本機 HTTP 服務 + 背景輪詢 + JSON API
│   ├── sources.py    # aihot.news 擷取與解析（平行擷取月份）
│   ├── predict.py    # 預測引擎（對數常態間隔 + 時段模型）
│   ├── engine.py     # 事件偵測與本機狀態持久化
│   ├── viewapi.py    # 無狀態檢視建構（serverless 重用）
│   ├── store.py      # 本機 JSON 狀態持久化
│   └── util.py       # HTTP、時區（Pacific/Beijing）與文字工具
├── api/              # Vercel serverless 函式（view / health / refresh）
├── public/           # 靜態前端（本機服務同樣提供）
├── docs/             # DNDL 物件表與目前建置截圖
├── tools/            # 滾動評估（evaluate_forecast.py）
├── tests/            # 標準函式庫單元測試 + 2026-12-06 內建快照
├── data/             # 本機執行狀態（state.json，自動產生）
├── vercel.json       # Vercel 部署設定
└── config.json       # 本機設定
```

## 更新與快取行為

**本機服務**（`app/server.py`）：背景輪詢器每 5 分鐘執行一次（`poll_interval` 300 秒），擷取來源，對照 `data/state.json` 偵測新事件與狀態變化並寫入本機狀態。`/api/view` 回傳目前檢視；`/api/health` 回報輪詢健康狀態與連續失敗次數；`/api/refresh` 啟動一次背景輪詢並回傳 HTTP 202。

**生產環境（Vercel）**：靜態前端加 Python serverless 函式，函式不保存持久狀態：

- 冷實例在請求檢視時擷取來源；熱實例重用快取的檢視 5 分鐘（`CACHE_TTL` 300 秒）。
- HTTP 回應帶 `max-age=60` 與 `s-maxage=120` 邊緣快取標頭。
- 事件日期在最近 48 小時內的會標記為 new。沒有告警，也不保存「首次發現」狀態。
- `/api/refresh` 即時重新整理並回傳更新後的檢視，HTTP 200。
- `/api/health` 回傳靜態的 `{"ok": true, "runtime": "vercel-serverless"}`，不檢查上游來源。
- `/api/view` 在上游擷取失敗時回傳 HTTP 502。

上游頁面本身每 10 分鐘更新。因此資料新鮮度受來源更新間隔、熱實例 5 分鐘快取以及 60/120 秒 HTTP 快取限制；服務採輪詢，不是即時資料流。

## 部署（Vercel）

生產站點：<https://reset.dreamnight.net.cn>

靜態前端（`public/`）加 Python serverless 函式（`api/`），函式重用 `app/` 中的擷取與預測邏輯。

```bash
vercel deploy --prod
```

部署注意：

- 專案的 **Framework Preset 必須設為 `Other`**。若被識別為 `Python`，Vercel 會要求單一應用入口，建置失敗。
- `.vercelignore` 必須排除 `main.py`、`app/main.py` 與 `app/server.py`，否則 Python 建置器會將它們誤認為應用入口。
- `includeFiles` 只接受**字串**形式的 glob（陣列會被拒絕）：`app/{__init__,util,sources,predict,viewapi}.py`。
- 部署保護需要關閉（`ssoProtection: null`），否則存取站點需要登入 Vercel。

## HTTP API

| 方法 | 路徑 | 本機服務 | 生產環境（Vercel） |
| --- | --- | --- | --- |
| GET | `/api/view` | 目前檢視：預測、狀態、統計、事件、時間軸、健康資訊 | 依請求建構相同檢視；上游擷取失敗回傳 502 |
| GET | `/api/health` | 輪詢健康狀態，含 `poll_count` 與連續失敗次數 | 靜態 OK 回應，不檢查上游 |
| POST | `/api/refresh` | 啟動背景輪詢，回傳 HTTP 202 | 即時重新整理並回傳更新後的檢視，HTTP 200 |

```bash
curl http://127.0.0.1:8787/api/view | python -m json.tool
```

## 預測模型

預測邏輯位於 `app/predict.py`：

1. **間隔分布** —— 取回溯視窗內的已確認 `quota_reset` 事件，計算相鄰重置的間隔，擬合對數常態分布，並對 24/48/72 小時與 7 天計算條件存活機率 `P(T ≤ elapsed + h | T > elapsed)`。
2. **中位剩餘時間** —— 以二分法求條件機率達到 50% 時的已等待時間（上限 21 天），使單一長間隔不會單獨決定點估計。
3. **時段視窗** —— 模型採用太平洋時間晚間發布視窗（16:30–21:30），對應美國日光節約時間的台北時間 07:30–12:30，其餘時間 08:30–13:30，並將預測日期收斂到該視窗。
4. **公告覆蓋** —— 若來源報告了已公布、尚未生效且視窗開始時間不早於 36 小時前的重置，則直接使用該視窗，進入 `announced` 模式並標註高信心。更早的待生效視窗視為過期，模型退回統計預測並附說明，不會輸出已過去日期的高信心預測。

信心標籤取決於間隔數量（重置次數減一）及其離散程度：

- 已確認重置 0–2 次：不給出機率預測，低信心。
- 3–7 個間隔：低。
- 8–14 個間隔：中。
- 15 個及以上間隔：僅當母體標準差不高於 `max(1.5, 0.6 × 中位數)` 時為高，否則為中。

該標籤只反映樣本量與離散程度，不是校準過的機率。

## 限制

- **經驗性強、雜訊大。** 重置間隔高度離散：2026-12-06 快照包含 19 個間隔，母體標準差約 7.7 天（平均 6.1 天），既有連續兩天重置（1 天、2 天間隔），也有 35 天間隔。機率僅供參考，不是承諾。
- **第三方轉述。** 服務依賴 AIHOT · Tibo Reset Monitor，該第三方頁面轉述 Tibo 的公開貼文。頁面結構變化、延遲或不可用都會影響儀表板。專案並非官方專案，與 OpenAI 無關聯。
- **歷史較短。** feed 覆蓋約 90 天（模型讀取最多 120 天）。預測至少需要 3 次已確認重置；信心標籤是啟發式規則。
- **評估樣本不足。** 滾動評估只有 16 筆預測，低於腳本要求的 30 筆門檻；相對基準的 Brier 差值 95% 區間包含 0，專案不聲稱模型優於基準。
- **只處理已公布的重置。** 只有當來源已報告待生效重置時才直接顯示；Tibo 尚未公布的重置無法預知。
- **生產環境的新鮮度與功能。** 生產環境無狀態、依請求擷取：沒有背景輪詢、不保存事件歷史、沒有告警；新鮮度取決於來源（10 分鐘更新）、5 分鐘熱快取與 60/120 秒邊緣快取。內建滾動評估數字來自 2026-12-06 快照；2026-12-20 查看線上輸出時顯示為已公布的待生效視窗，目前間隔沒有已確認樣本。
- **時間近似。** 來源只公布日期，沒有具體時刻；評估將目標重置時間近似為台北時間 12:00。

## 評估（留出、依時間順序）

`tools/evaluate_forecast.py` 無前視地重播生產預測邏輯：

- 對前 3 次之後的每個已確認重置，以當天台北時間 12:00 為起點，且只使用日期不晚於起點的事件。
- 目標為下一次已確認重置的日期，其時間近似為台北時間 12:00。
- 基準為在同一訓練間隔上估計的經驗條件頻率 `P(elapsed < T ≤ elapsed + h | T > elapsed)`。
- 不確定性來自對預測的配對 bootstrap：重取樣 2,000 次，隨機種子 `20261206`。

內建快照 `tests/fixtures/aihot_events_2026-12-06.json`（擷取於 2026-12-06 20:46 +08）：37 個事件 —— 20 次已確認重置、10 張重置卡、5 次推論重置、2 張推論卡片；19 個間隔，16 筆預測。

| 指標 | 模型 | 基準 | 差值（95% CI） |
| --- | --- | --- | --- |
| 彙總 Brier（24/48/72h/7d） | 0.1861 | 0.1964 | −0.0103（−0.0519 至 +0.0327） |
| 點預測 MAE（天） | 4.000 | 4.250 | −0.250（−0.688 至 +0.188） |
| 日期完全命中 | 3/16（18.8%） | 3/16（18.8%） | — |
| 誤差 1 天內 | 7/16（43.8%） | 6/16（37.5%） | — |

機率基準為經驗條件頻率；點預測基準為中位間隔（MAE 4.250 天）。

![依預測跨度劃分的 Brier 分數與點預測誤差](docs/evaluation.png)

*左：各預測跨度的 Brier 分數，模型對比經驗基準。右：預測重置日期的平均絕對誤差。兩者均來自同一份 2026-12-06 快照（N=16）。*

中位剩餘時間覆蓋率 10/16 = 0.625（95% CI 0.386–0.815，目標 0.5），彙總 Brier 技能分 0.0525。腳本結論為 `INSUFFICIENT_SAMPLE`（N=16 < 30）：這些數字只描述該快照，不能證明線上準確率。

```bash
python tools/evaluate_forecast.py
python tools/evaluate_forecast.py --fetch   # 擷取新快照
```

## 設計

前端使用 **DNDL 4.0（明日方舟介面語言）**，消費 `dreamnight-design` 固定層，不改動固定層：

- `public/vendor/dndl4/` 保存從 `dreamnight-design` 分支 `dndl-4.0` 提交 `44ae52b` 複製的固定層（`tokens.css`、`dndl.css`、`js/dndl.js`、`assets/icons.svg`、`mark.svg`、`favicon.svg`、`assets/fonts`），與上游逐位元組一致；舊 vendor 目錄已刪除。
- 頁面使用 DNDL 4.0 外殼（ink 頂欄、ink 頁首、paper 正文、ink 頁尾）與 DNDL 元件；產品布局寫在 `rr-` 類中，只消費 `var(--dndl-*)` 語意角色。
- 直角（圓角 0），三字體角色（Noto Sans SC / Saira / IBM Plex Mono），控制項高度 24/30/36/44/48，無漸層、玻璃、模糊或陰影；動效只解釋狀態，並遵循 `prefers-reduced-motion`。
- paper 為主表面，頂欄、頁首與頁尾為明確的 ink 表面；沒有主題切換。
- 物件優先：下次重置視窗是唯一主體，預測與狀態並列；統計、30 天時間軸、事件台帳與模型證據作為支撐（`docs/dndl-objects.md`；4.0 決策見 `docs/DNDL-DECISIONS.md`）。
- 載入、樣本不足與連線失敗狀態會清空或保留受影響物件的缺失狀態；請求失敗時不會把上一次回應留在畫面上。
- 事件列透過帶 `aria-expanded` 的按鈕原地展開，切換 `hidden`；沒有彈窗，Esc 收起該列並歸還焦點。30 天網格保留全部 30 天，390 px 下無需水平捲動。
- 重新整理時原地更新數值，不重播頁面入場動效。

目前建置截圖（`docs/screenshots/dndl4/`）：

- `tibo-1440.png` —— 1440 px 首屏：ink 頁首、統計列、預測與狀態面板。
- `tibo-full-1440.png` —— 1440 px 整頁：證據面板、事件台帳與 ink 頁尾。
- `tibo-390.png` —— 390 px 布局：單欄，無水平溢出。
- `tibo-events-1440.png` —— 原地展開的事件列。
- `tibo-loading-1440.png` —— 首次請求等待中：中性載入狀態與占位。
- `tibo-empty-1440.png` —— 零樣本狀態：不顯示視窗與機率，也不顯示占位事件。
- `tibo-error-1440.png` —— `/api/view` 失敗：所有面板清空，提供重試，不保留舊資料。
- `tibo-menu-390.png` —— 390 px 抽屜導覽。
- `docs/screenshots/before/` 保留遷移前舊設計語言的截圖（1440/390）用於對比。

## 免責聲明

這是一個第三方監測與預測專案，**與 OpenAI 沒有隸屬、認可或關聯關係**。所有預測均為基於第三方來源公開歷史的經驗推論。請以 Tibo 的官方表述以及你在 Codex 中的實際用量為準。

## 相關

- [dreamnight-portal](https://github.com/dreamnight16/dreamnight-portal) —— 列出本專案的個人入口
- [dreamnight-design](https://github.com/dreamnight16/dreamnight-design) —— DNDL 4.0 規範

## 授權條款

[MIT](LICENSE)
