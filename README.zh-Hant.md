**語言：** [English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-Hant.md) | [日本語](README.ja.md)

# Tibo 重置雷達

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/dependencies-zero-brightgreen" alt="零依賴">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License">
  <img src="https://img.shields.io/badge/live-reset.dreamnight.net.cn-59AAA5" alt="線上">
</p>

即時偵測 **Tibo 是否重置 Codex 額度**，並預測下一次重置視窗。

Tibo 指 [Thibault Sottiaux](https://x.com/thsottiaux)——OpenAI Codex 產品負責人，被社群稱為「賽博義父 / 重置之神」。他掌握著 Codex 額度的重置按鈕，經常在毫無預告的情況下全域重置額度。本專案持續盯著他的公開發言，一旦出現新的重置就立刻標記，並依歷史規律給出下一次重置的機率與時間視窗。

**線上網址：** <https://reset.dreamnight.net.cn>

<p align="center">
  <img src="docs/screenshots/dndl4/tibo-1440.png" alt="Tibo 重置雷達主介面（DNDL 4.0）：終端報頭、90 天統計、下一次重置預測與目前狀態面板" width="100%">
</p>
<p align="center"><sub>DNDL 4.0 目前建置 1440 寬實拍。主視覺是下一次重置視窗；終端報頭承載資料源事實、即時狀態與重新整理，樣本數與啟發式信賴度標籤緊鄰預測，不把標籤當成校準機率。</sub></p>

---

## 它能做什麼

| 能力 | 說明 |
| --- | --- |
| **即時偵測** | 背景每 5 分鐘輪詢一次資料來源；發現新的重置事件、狀態變化或涉及額度的新貼文時記錄告警。 |
| **事件分類** | 自動區分「額度重置 / 重置確認 / 發重置卡」，以及資料來源標註的「推算重置 / 推算發卡」；推算事件按日歸檔，但不進入確認重置樣本。 |
| **機率預測** | 依歷史間隔分布，給出未來 24h / 48h / 72h / 7 天的重置機率。 |
| **視窗預測** | 結合 Tibo 的操作時段規律，把預測收斂到具體的北京時間視窗（如 `10月15日 07:30–12:30`）。 |
| **留出評估** | 可重現的 walk-forward 腳本報告樣本數、經驗基線、Brier/MAE 與 bootstrap 區間；目前快照明確標為描述性結果，不當作準確率聲明。 |
| **儀表板** | 即時網頁展示預測、狀態、90 天統計、時間軸、Tibo 原帖與事件紀錄。 |
| **零依賴執行** | 後端只用 Python 標準函式庫；前端只用原生 HTML/CSS/JS，無需建置。 |

---

## 資料來源

資料來自第三方聚合站 **AIHOT · Tibo重置監控**（`https://aihot.news/codex-reset`），它每 10 分鐘更新一次，彙整了 Tibo 的公開 X 貼文、推算的北京時間生效視窗、適用範圍與歷史日曆。

- **無需 X API Token**，不抓取 X，不需要登入。
- 一次採集即可拿到約 90 天的完整事件歷史與當日類型。
- 這是第三方頁面，非 OpenAI 官方；資料以 Tibo 的公開發言為準。

> 說明：社群另有開源專案 `orange90/tibo_reset_reminder_skill`（一個 Agent Skill，附帶公共 Feed）。本專案建置時該 Feed 已不可用，因此未直接複用它，而是自建採集與預測鏈路，僅參考其領域思路。

---

## 快速開始

需要 **Python 3.11+**（無第三方依賴）。

```bash
# 啟動服務（預設 http://127.0.0.1:8787）
python -m app.main

# 只輪詢一次並印出預測摘要
python -m app.main --once

# 不連網，僅依本機快取印出預測
python -m app.main --predict

# 指定連接埠
python -m app.main --port 9000

# 執行測試（僅標準函式庫）
python -m unittest discover -s tests -v

# 在隨附快照上重現 walk-forward 評估
python tools/evaluate_forecast.py
```

Windows 可直接雙擊 `run.bat`，macOS / Linux 用 `./run.sh`。

啟動後以瀏覽器開啟 **http://127.0.0.1:8787** 即可看到儀表板。

---

## 目錄結構

```
tibo/
├── app/
│   ├── main.py       # 本機入口：載入設定、啟動服務 / 單次輪詢
│   ├── server.py     # 本機 HTTP 服務 + 背景輪詢執行緒 + JSON API
│   ├── sources.py    # aihot.news 採集與解析（歷史月份並行抓取）
│   ├── predict.py    # 預測引擎（對數常態間隔模型 + 時段模型）
│   ├── engine.py     # 編排：採集 -> 偵測 -> 預測 -> 持久化
│   ├── viewapi.py    # 無狀態視圖建構（雲端 Serverless 重用）
│   ├── store.py      # 本機 JSON 狀態持久化
│   └── util.py       # HTTP、時區（太平洋/北京）與文字工具
├── api/              # Vercel Serverless 函式（view / health / refresh）
├── public/           # 靜態前端（Vercel 靜態目錄，本機服務同源提供）
├── docs/             # DNDL 物件表與目前建置截圖
├── tools/            # walk-forward 評估腳本（evaluate_forecast.py）
├── tests/            # 標準函式庫單元測試 + 2026-12-06 資料快照
├── data/             # 本機執行時狀態（state.json，自動產生）
├── vercel.json       # Vercel 部署設定
└── config.json       # 本機設定
```

---

## 部署（Vercel）

線上網址：**https://reset.dreamnight.net.cn**

架構：靜態前端（`public/`）+ Python Serverless 函式（`api/`）。函式重用 `app/` 中的採集與預測邏輯，無持久化，以事件日期距今 48 小時作為「新」的判定；熱實例內做 5 分鐘 TTL 快取。

```bash
vercel deploy --prod
```

注意事項（踩過的坑）：

- 專案 **Framework Preset 必須為 `Other`**。若被識別為 `Python`，Vercel 會要求單一應用入口而建置失敗。
- `.vercelignore` 需排除 `main.py` / `app/main.py` / `app/server.py`——它們會被 Python 建置器誤判為應用入口。
- `includeFiles` 只接受**字串** glob（陣列會報錯），用 `app/{__init__,util,sources,predict,viewapi}.py` 精確引入。
- 部署保護需關閉（`ssoProtection: null`），否則線上連結會要求 Vercel 登入。

---

## HTTP API

| 方法 | 路徑 | 說明 |
| --- | --- | --- |
| GET | `/api/view` | 完整視圖：預測、狀態、統計、事件、時間軸、健康度 |
| GET | `/api/health` | 服務與輪詢健康度 |
| POST | `/api/refresh` | 強制刷新一次 |

```bash
curl http://127.0.0.1:8787/api/view | python -m json.tool
```

---

## 預測模型（可解釋）

預測**不是黑箱**，由三部分組成，全部在 `app/predict.py`：

1. **間隔分布**：取最近約 90 天所有「額度重置」日，計算相鄰間隔，擬合**對數常態分布**；用條件生存機率
   `P(T ≤ 已過時間 + h | T > 已過時間)` 給出未來 24/48/72 小時與 7 天的機率。
2. **中位剩餘時間**：把條件機率達到 50% 的時刻作為預測基準日，避免被個別超長間隔（目前快照中為 35 天）拉偏。
3. **時段模型**：Tibo 多在太平洋時間傍晚（16:30–21:30）按下重置按鈕，對應**北京時間次日早上**——
   夏令時 `07:30–12:30`，冬令時 `08:30–13:30`。預測日會收斂到這個視窗。

若資料來源顯示**已有等待生效的重置**，且視窗開始時間距現在不超過 36 小時，則直接採用並標記為「已宣布 · 高信心」。更早的 pending 視窗視為資料來源未更新：回退到模型並寫入說明，不再直接輸出已經過去的高信心日期。

### 侷限性

- 重置間隔波動很大：2026-12-06 快照的 19 個間隔，母體標準差約 7.7 天，且常出現連續多日重置。機率是**參考值**，不是承諾。
- 只涵蓋約 90 天歷史。確認重置少於 3 次時不給機率；3–7 個間隔為低信心，8–14 個為中信心；15 個以上且離散度較低時才為高信心。
- 「高/中/低」信心只反映樣本量和間隔離散度，不是經過校準的機率。
- walk-forward 評估只有 16 條預測，低於腳本設定的 30 條門檻；它只描述這一份快照，不代表線上準確率。
- 點預測相對實際重置日期的 MAE 為 4.0 天（基線 4.25 天），且與基線的 Brier 差異 95% 區間包含 0；本專案不聲稱模型優於基線。
- 無法預知 Tibo 未公布的計畫性重置（如大版本發布、里程碑慶典）。

---

## 評估（按時間留出）

`tools/evaluate_forecast.py` 在不接觸未來的前提下回放生產預測器：

- 從第 4 次確認重置起，每次以當天北京時間 12:00 為起點；只有日期不晚於起點的事件進入模型。
- 目標是下一次確認重置的日期；資料來源只有日期沒有時刻，因此實際時刻也用北京時間 12:00 代理。
- 基線是同一訓練間隔上的經驗條件頻率 `P(已過時間 < T ≤ 已過時間 + h | T > 已過時間)`。
- 不確定性用按預測樣本配對的 bootstrap：2000 次重採樣，seed `20261206`。

隨附快照 `tests/fixtures/aihot_events_2026-12-06.json`（採集於 2026-12-06 20:46 +08）：37 個事件、20 次確認重置、19 個間隔、16 條預測。

| 指標 | 模型 | 基線 | 差異（95% CI） |
| --- | --- | --- | --- |
| 合併 Brier（24/48/72h/7d） | 0.1861 | 0.1964 | −0.0103（−0.0519 至 +0.0327） |
| 點預測 MAE（天） | 4.000 | 4.250 | −0.250（−0.688 至 +0.188） |
| 日期完全命中 | 3/16（18.8%） | 3/16（18.8%） | — |
| 誤差 ≤1 天 | 7/16（43.8%） | 6/16（37.5%） | — |

![各預測時段的 Brier 分數與點預測誤差](docs/evaluation.png)

*左：各預測時段的 Brier 分數，模型與經驗基線對比。右：預測重置日期的平均絕對誤差。資料均來自 2026-12-06 的單一快照（N=16），樣本量判定見下文。*

中位殘差覆蓋率 10/16 = 0.625（95% CI 0.386–0.815；目標 0.5），合併 Brier skill score 為 0.0525。腳本判定為 `INSUFFICIENT_SAMPLE`（N=16 < 30）：這些數字只描述目前快照，不構成線上準確率。

```bash
python tools/evaluate_forecast.py
python tools/evaluate_forecast.py --fetch   # 採集一份新快照
```

## 介面設計

前端消費 **DNDL 4.0（Arknights interface language）**，不改動固定層：

- `public/vendor/dndl4/` 中的固定層複製自 `dreamnight-design` `dndl-4.0` 分支提交 `44ae52b`（`tokens.css`、`dndl.css`、`js/dndl.js`、`assets/icons.svg`、`mark.svg`、`favicon.svg`、`assets/fonts`），與上游逐位元組一致；舊版 vendor 目錄已刪除。
- 頁面使用 DNDL 4.0 外殼（終端頂欄、終端報頭、紙面主體、終端頁尾）與 DNDL 元件；產品版面寫在 `rr-` 前綴類別裡，只消費 `var(--dndl-*)` 角色。
- 直角（圓角 0）、三字體角色（Noto Sans SC / Saira / IBM Plex Mono）、控制項高度 24/30/36/44/48；無漸層、玻璃、模糊與陰影；動效只解釋狀態並支援 `prefers-reduced-motion`。
- 紙面是主表面，頂欄、報頭與頁尾是顯式的終端表面；不提供主題切換。
- 物件先行：下一次重置視窗是唯一主體，預測與狀態左右並列；統計條、30 天時間帶、事件帳本與模型證據都是它的支撐物件（物件表見 `docs/dndl-objects.md`，4.0 決策見 `docs/DNDL-DECISIONS.md`）。
- 載入、樣本不足和連線失敗狀態會清空或暫不顯示受影響的物件；請求失敗時不會把上一次回應留在頁面上。
- 事件列由帶 `aria-expanded` 的按鈕在原位切換 `hidden` 展開，不彈 modal；Esc 收起並歸還焦點。30 天掃描以 30 欄網格保留全部日期，390 寬下無需橫向捲動。
- 重新整理只更新數值與條寬，不重播整頁入場。
- 這是視覺語言遷移，不構成新的預測準確率聲明。

目前建置截圖（`docs/screenshots/dndl4/`）：
- `tibo-1440.png` — 1440 px 首屏；終端報頭、統計條、預測與狀態雙面板。
- `tibo-full-1440.png` — 1440 px 全頁；預測依據、事件帳本與終端頁尾。
- `tibo-390.png` — 390 px 版面；單欄，無橫向溢出。
- `tibo-events-1440.png` — 事件列原位展開。
- `tibo-loading-1440.png` — 首次請求未返回：中性載入狀態與佔位文案。
- `tibo-empty-1440.png` — 零樣本狀態：不給出視窗與機率，也不注入佔位事件。
- `tibo-error-1440.png` — `/api/view` 失敗：所有面板清空，提供重試，不保留舊資料。
- `tibo-menu-390.png` — 390 px 抽屜導覽。
- `docs/screenshots/before/` 保留遷移前（上一版設計語言）截圖（1440/390）作對照。

---

## 免責聲明

本專案是第三方監測工具，**與 OpenAI 無關**。所有預測均為基於公開歷史的經驗推斷，請以 Tibo 的官方發言與你在 Codex 內的實際用量為準。

---

## 相關專案

- [dreamnight-portal](https://github.com/dreamnight16/dreamnight-portal) — 收錄本專案的個人入口網站
- [dreamnight-design](https://github.com/dreamnight16/dreamnight-design) — DNDL 4.0 規範

---

## 授權

[MIT](LICENSE)

---

<div align="center">

**Language / 语言 / 言語**

[**English**](README.md) | [**简体中文**](README.zh-CN.md) | [**繁體中文**](README.zh-Hant.md) | [**日本語**](README.ja.md)

</div>
