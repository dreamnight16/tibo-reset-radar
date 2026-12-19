**语言：** [English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-Hant.md) | [日本語](README.ja.md)

# Tibo 重置雷达

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/dependencies-zero-brightgreen" alt="零依赖">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License">
  <img src="https://img.shields.io/badge/live-reset.dreamnight.net.cn-59AAA5" alt="在线">
</p>

实时检测 **Tibo 是否重置 Codex 额度**，并预测下一次重置窗口。

Tibo 指 [Thibault Sottiaux](https://x.com/thsottiaux)——OpenAI Codex 产品负责人，被社区称为「赛博义父 / 重置之神」。他掌握着 Codex 额度的重置按钮，经常在毫无预告的情况下全局重置额度。本项目持续盯着他的公开动态，一旦出现新的重置就立刻标记，并基于历史规律给出下一次重置的概率与时间窗口。

**线上地址：** <https://reset.dreamnight.net.cn>

<p align="center">
  <img src="docs/screenshots/dndl4/tibo-1440.png" alt="Tibo 重置雷达主界面（DNDL 4.0）：终端报头、90 天统计、下一次重置预测与当前状态面板" width="100%">
</p>
<p align="center"><sub>当前构建 1440 宽实拍。主视觉是下一次重置窗口；样本量与启发式置信度标签紧邻预测，不把标签当作校准概率。</sub></p>

---

## 它能做什么

| 能力 | 说明 |
| --- | --- |
| **实时检测** | 后台每 5 分钟轮询一次数据源；发现新的重置事件、状态变化或涉及额度的新帖时记录告警。 |
| **事件分类** | 自动区分「额度重置 / 重置确认 / 发重置卡」，以及数据源标注的「推算重置 / 推算发卡」；推算事件按日归档，但不进入确认重置样本。 |
| **概率预测** | 基于历史间隔分布，给出未来 24h / 48h / 72h / 7 天的重置概率。 |
| **窗口预测** | 结合 Tibo 的操作时段规律，把预测收敛到具体的北京时间窗口（如 `10月15日 07:30–12:30`）。 |
| **留出评估** | 可复现的 walk-forward 脚本报告样本数、经验基线、Brier/MAE 与 bootstrap 区间；当前快照明确标为描述性结果，不当作准确率声明。 |
| **仪表盘** | 实时网页展示预测、状态、90 天统计、时间轴、Tibo 原帖与事件记录。 |
| **零依赖运行** | 后端只用 Python 标准库；前端只用原生 HTML/CSS/JS，无需构建。 |

---

## 数据来源

数据来自第三方聚合站 **AIHOT · Tibo重置监控**（`https://aihot.news/codex-reset`），它每 10 分钟更新一次，汇总了 Tibo 的公开 X 帖子、推算的北京时间生效窗口、适用范围与历史日历。

- **无需 X API Token**，不抓取 X，不需要登录。
- 一次采集即可拿到约 90 天的完整事件历史与当日类型。
- 这是第三方页面，非 OpenAI 官方；数据以 Tibo 的公开发言为准。

> 说明：社区另有开源项目 `orange90/tibo_reset_reminder_skill`（一个 Agent Skill，附带公共 Feed）。本项目搭建时该 Feed 已不可用，因此未直接复用它，而是自建采集与预测链路，仅参考其领域思路。

---

## 快速开始

需要 **Python 3.11+**（无第三方依赖）。

```bash
# 启动服务（默认 http://127.0.0.1:8787）
python -m app.main

# 只轮询一次并打印预测摘要
python -m app.main --once

# 不联网，仅基于本地缓存打印预测
python -m app.main --predict

# 指定端口
python -m app.main --port 9000

# 运行测试（仅标准库）
python -m unittest discover -s tests -v

# 在随附快照上复现 walk-forward 评估
python tools/evaluate_forecast.py
```

Windows 可直接双击 `run.bat`，macOS / Linux 用 `./run.sh`。

启动后浏览器打开 **http://127.0.0.1:8787** 即可看到仪表盘。

---

## 目录结构

```
tibo/
├── app/
│   ├── main.py       # 本地入口：加载配置、启动服务 / 单次轮询
│   ├── server.py     # 本地 HTTP 服务 + 后台轮询线程 + JSON API
│   ├── sources.py    # aihot.news 采集与解析（历史月份并行抓取）
│   ├── predict.py    # 预测引擎（对数正态间隔模型 + 时段模型）
│   ├── engine.py     # 编排：采集 -> 检测 -> 预测 -> 持久化
│   ├── viewapi.py    # 无状态视图构建（云端 Serverless 复用）
│   ├── store.py      # 本地 JSON 状态持久化
│   └── util.py       # HTTP、时区（太平洋/北京）与文本工具
├── api/              # Vercel Serverless 函数（view / health / refresh）
├── public/           # 静态前端（Vercel 静态目录，本地服务同源提供）
├── docs/             # DNDL 对象表与当前构建截图
├── tools/            # walk-forward 评估脚本（evaluate_forecast.py）
├── tests/            # 标准库单元测试 + 2026-12-06 数据快照
├── data/             # 本地运行时状态（state.json，自动生成）
├── vercel.json       # Vercel 部署配置
└── config.json       # 本地配置
```

---

## 部署（Vercel）

线上地址：**https://reset.dreamnight.net.cn**

架构：静态前端（`public/`）+ Python Serverless 函数（`api/`）。函数复用 `app/` 中的采集与预测逻辑，无持久化，以事件日期距今 48 小时作为「新」的判定；热实例内做 5 分钟 TTL 缓存。

```bash
vercel deploy --prod
```

注意事项（踩过的坑）：

- 项目 **Framework Preset 必须为 `Other`**。若被识别为 `Python`，Vercel 会要求单一应用入口而构建失败。
- `.vercelignore` 需排除 `main.py` / `app/main.py` / `app/server.py`——它们会被 Python 构建器误判为应用入口。
- `includeFiles` 只接受**字符串** glob（数组会报错），用 `app/{__init__,util,sources,predict,viewapi}.py` 精确引入。
- 部署保护需关闭（`ssoProtection: null`），否则线上链接会要求 Vercel 登录。

---

## HTTP API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/view` | 完整视图：预测、状态、统计、事件、时间轴、健康度 |
| GET | `/api/health` | 服务与轮询健康度 |
| POST | `/api/refresh` | 强制刷新一次 |

```bash
curl http://127.0.0.1:8787/api/view | python -m json.tool
```

---

## 预测模型（可解释）

预测**不是黑箱**，由三部分组成，全部在 `app/predict.py`：

1. **间隔分布**：取最近约 90 天所有「额度重置」日，计算相邻间隔，拟合**对数正态分布**；用条件生存概率
   `P(T ≤ 已过时间 + h | T > 已过时间)` 给出未来 24/48/72 小时与 7 天的概率。
2. **中位剩余时间**：把条件概率达到 50% 的时刻作为预测基准日，避免被个别超长间隔（当前快照中为 35 天）拉偏。
3. **时段模型**：Tibo 多在太平洋时间傍晚（16:30–21:30）按下重置按钮，对应**北京时间次日早上**——
   夏令时 `07:30–12:30`，冬令时 `08:30–13:30`。预测日会收敛到这个窗口。

若数据源显示**已有等待生效的重置**，且窗口开始时间距当前不超过 36 小时，则直接采用并标记为「已宣布 · 高置信」。更早的 pending 窗口视为数据源未更新：回退到模型并写入说明，不再直出已经过去的高置信日期。

### 局限性

- 重置间隔波动很大：2026-12-06 快照的 19 个间隔，总体标准差约 7.7 天，且常出现连续多日重置。概率是**参考值**，不是承诺。
- 只覆盖约 90 天历史。确认重置少于 3 次时不给概率；3–7 个间隔为低置信，8–14 个为中置信；15 个以上且离散度较低时才为高置信。
- “高/中/低”置信度只反映样本量和间隔离散度，不是经过校准的概率。
- walk-forward 评估只有 16 条预测，低于脚本设定的 30 条门槛；它只描述这一份快照，不代表线上准确率。
- 点预测相对实际重置日期的 MAE 为 4.0 天（基线 4.25 天），且与基线的 Brier 差异 95% 区间包含 0；本项目不声称模型优于基线。
- 无法预知 Tibo 未公布的计划性重置（如大版本发布、里程碑庆典）。

---

## 评估（按时间留出）

`tools/evaluate_forecast.py` 在不接触未来的前提下回放生产预测器：

- 从第 4 次确认重置起，每次以当天北京时间 12:00 为起点；只有日期不晚于起点的事件进入模型。
- 目标是下一次确认重置的日期；数据源只有日期没有时刻，因此实际时刻也用北京时间 12:00 代理。
- 基线是同一训练间隔上的经验条件频率 `P(已过时间 < T ≤ 已过时间 + h | T > 已过时间)`。
- 不确定性用按预测样本配对的 bootstrap：2000 次重采样，seed `20261206`。

随附快照 `tests/fixtures/aihot_events_2026-12-06.json`（采集于 2026-12-06 20:46 +08）：37 个事件、20 次确认重置、19 个间隔、16 条预测。

| 指标 | 模型 | 基线 | 差异（95% CI） |
| --- | --- | --- | --- |
| 合并 Brier（24/48/72h/7d） | 0.1861 | 0.1964 | −0.0103（−0.0519 至 +0.0327） |
| 点预测 MAE（天） | 4.000 | 4.250 | −0.250（−0.688 至 +0.188） |
| 日期完全命中 | 3/16（18.8%） | 3/16（18.8%） | — |
| 误差 ≤1 天 | 7/16（43.8%） | 6/16（37.5%） | — |

![各预测时段的 Brier 分数与点预测误差](docs/evaluation.png)

*左：各预测时段的 Brier 分数，模型与经验基线对比。右：预测重置日期的平均绝对误差。数据均来自 2026-12-06 的单一快照（N=16），样本量判定见下文。*

中位残差覆盖率 10/16 = 0.625（95% CI 0.386–0.815；目标 0.5），合并 Brier skill score 为 0.0525。脚本判定为 `INSUFFICIENT_SAMPLE`（N=16 < 30）：这些数字只描述当前快照，不构成线上准确率。

```bash
python tools/evaluate_forecast.py
python tools/evaluate_forecast.py --fetch   # 采集一份新快照
```

## 界面设计

前端消费 **DNDL 4.0（Arknights interface language）**，不改动固定层：

- `public/vendor/dndl4/` 中的固定层复制自 `dreamnight-design` `dndl-4.0` 分支提交 `44ae52b`（`tokens.css`、`dndl.css`、`js/dndl.js`、`assets/icons.svg`、`mark.svg`、`favicon.svg`、`assets/fonts`），与上游逐字节一致；旧版 vendor 目录已删除。
- 页面使用 DNDL 4.0 外壳（终端顶栏、终端报头、纸面主体、终端页脚）与 DNDL 组件；产品布局写在 `rr-` 前缀类里，只消费 `var(--dndl-*)` 角色。
- 直角（圆角 0）、三字体角色（Noto Sans SC / Saira / IBM Plex Mono）、控件高度 24/30/36/44/48；无渐变、玻璃、模糊与阴影；动效只解释状态并支持 `prefers-reduced-motion`。
- 纸面是主表面，顶栏、报头与页脚是显式的终端表面；不提供主题切换。
- 对象先行：下一次重置窗口是唯一主体，预测与状态左右并列；统计条、30 天时间带、事件账本和模型证据都是它的支撑对象（对象表见 `docs/dndl-objects.md`，4.0 决策见 `docs/DNDL-DECISIONS.md`）。
- 加载、样本不足和连接失败状态会清空或暂不显示受影响的对象；请求失败时不会把上一次响应留在页面上。
- 事件行由带 `aria-expanded` 的按钮在原位切换 `hidden` 展开，不弹 modal；Esc 收起并归还焦点。30 天扫描以 30 列网格保留全部日期，390 宽下无需横向滚动。
- 刷新只更新数值与条宽，不重播整页入场。
- 这是视觉语言迁移，不构成新的预测准确率声明。

当前构建截图（`docs/screenshots/dndl4/`）：
- `tibo-1440.png` — 1440 px 首屏；终端报头、统计条、预测与状态双面板。
- `tibo-full-1440.png` — 1440 px 全页；预测依据、事件账本与终端页脚。
- `tibo-390.png` — 390 px 布局；单列，无横向溢出。
- `tibo-events-1440.png` — 事件行原位展开。
- `tibo-loading-1440.png` — 首次请求未返回：中性加载状态与占位文案。
- `tibo-empty-1440.png` — 零样本状态：不给出窗口与概率，也不注入占位事件。
- `tibo-error-1440.png` — `/api/view` 失败：所有面板清空，提供重试，不保留旧数据。
- `tibo-menu-390.png` — 390 px 抽屉导航。
- `docs/screenshots/before/` 保留迁移前（上一版设计语言）截图（1440/390）作对照。

---

## 免责声明

本项目是第三方监测工具，**与 OpenAI 无关**。所有预测均为基于公开历史的经验推断，请以 Tibo 的官方发言与你在 Codex 内的实际用量为准。

---

## 相关项目

- [dreamnight-portal](https://github.com/dreamnight16/dreamnight-portal) — 收录本项目的个人门户
- [dreamnight-design](https://github.com/dreamnight16/dreamnight-design) — DNDL 4.0 规范

---

## 许可

[MIT](LICENSE)

---

<div align="center">

**Language / 语言 / 言語**

[**English**](README.md) | [**简体中文**](README.zh-CN.md) | [**繁體中文**](README.zh-Hant.md) | [**日本語**](README.ja.md)

</div>
