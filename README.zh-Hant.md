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

---

## 它能做什麼

| 能力 | 說明 |
| --- | --- |
| **即時偵測** | 背景每 5 分鐘輪詢一次資料來源；發現新的重置事件、狀態變化或涉及額度的新貼文時記錄告警。 |
| **事件分類** | 自動區分「額度重置 / 重置確認 / 發重置卡」三種事件，並按日歸檔。 |
| **機率預測** | 依歷史間隔分布，給出未來 24h / 48h / 72h / 7 天的重置機率。 |
| **視窗預測** | 結合 Tibo 的操作時段規律，把預測收斂到具體的北京時間視窗（如 `10月15日 07:30–12:30`）。 |
| **儀表板** | 即時網頁展示預測、狀態、90 天統計、時間軸、Tibo 原帖與事件紀錄。 |
| **零依賴執行** | 後端只用 Python 標準函式庫；前端只用原生 HTML/CSS/JS，無需建置。 |

---

## 資料來源

資料來自第三方聚合站 **AIHOT · Tibo重置監控**（`https://aihot.news/codex-reset`），它每 10 分鐘更新一次，彙整了 Tibo 的公開 X 貼文、推算的北京時間生效視窗、適用範圍與歷史日曆。

- **無需 X API Token**，不抓取 X，不需要登入。
- 一次採集即可拿到約 90 天的完整事件歷史與當日類型。
- 這是第三方頁面，非 OpenAI 官方；資料以 Tibo 的公開發言為準。

> 說明：社群另有開源專案 `orange90/tibo_reset_reminder_skill`（一個 Agent Skill，附帶公共 Feed）。經實測其公共 Feed **已失效**（最後一次成功為 2026-08-23，連續失敗 28594 次），因此本專案未直接複用它，而是自建採集與預測鏈路，僅參考其領域思路。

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
├── tests/            # 標準函式庫單元測試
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
2. **中位剩餘時間**：把條件機率達到 50% 的時刻作為預測基準日，避免被個別超長間隔（如 19 天）拉偏。
3. **時段模型**：Tibo 多在太平洋時間傍晚（16:30–21:30）按下重置按鈕，對應**北京時間次日早上**——
   夏令時 `07:30–12:30`，冬令時 `08:30–13:30`。預測日會收斂到這個視窗。

若資料來源顯示**已有等待生效的重置**，則直接採用 Tibo 公布的視窗，標記為「已宣布 · 高信心」。

### 侷限性

- 重置間隔波動很大（歷史標準差約 ±4.5 天），且常出現「連續多日重置」的爆發期，因此機率是**參考值**，不是承諾。
- 只涵蓋約 90 天歷史；樣本量不足時不給預測。
- 無法預知 Tibo 未公布的計畫性重置（如大版本發布、里程碑慶典）。

---

## 介面設計

前端嚴格遵循 **DNDL v1.0（DreamNight Design Language）**：

- 直角幾何（`border-radius: 0`），不使用圓角卡片與膠囊按鈕；
- 大面積品牌實色色塊（預測區塊用品牌 Teal），文字用語意色 `--dn-text-on-color` 保證對比度；
- 表達性排版：Display 300 字重、Kicker 大寫加字距；
- 層級用陰影表達（僅在 hover 上浮），頂部導覽用 Acrylic 材質並有不透明回退；
- 動效解釋狀態變化，支援 `prefers-reduced-motion`，刷新時不重播整頁入場動畫。

設計 Token 來自 `public/vendor/dndl/`，未修改任何品牌原始色值。

---

## 免責聲明

本專案是第三方監測工具，**與 OpenAI 無關**。所有預測均為基於公開歷史的經驗推斷，請以 Tibo 的官方發言與你在 Codex 內的實際用量為準。

---

## 相關專案

- [dreamnight-portal](https://github.com/dreamnight16/dreamnight-portal) — 收錄本專案的個人入口網站
- [dreamnight-design](https://github.com/dreamnight16/dreamnight-design) — DNDL v1.0 品牌規範

---

## 授權

[MIT](LICENSE)

---

<div align="center">

**Language / 语言 / 言語**

[**English**](README.md) | [**简体中文**](README.zh-CN.md) | [**繁體中文**](README.zh-Hant.md) | [**日本語**](README.ja.md)

</div>
