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

---

## 它能做什么

| 能力 | 说明 |
| --- | --- |
| **实时检测** | 后台每 5 分钟轮询一次数据源；发现新的重置事件、状态变化或涉及额度的新帖时记录告警。 |
| **事件分类** | 自动区分「额度重置 / 重置确认 / 发重置卡」三种事件，并按日归档。 |
| **概率预测** | 基于历史间隔分布，给出未来 24h / 48h / 72h / 7 天的重置概率。 |
| **窗口预测** | 结合 Tibo 的操作时段规律，把预测收敛到具体的北京时间窗口（如 `10月15日 07:30–12:30`）。 |
| **仪表盘** | 实时网页展示预测、状态、90 天统计、时间轴、Tibo 原帖与事件记录。 |
| **零依赖运行** | 后端只用 Python 标准库；前端只用原生 HTML/CSS/JS，无需构建。 |

---

## 数据来源

数据来自第三方聚合站 **AIHOT · Tibo重置监控**（`https://aihot.news/codex-reset`），它每 10 分钟更新一次，汇总了 Tibo 的公开 X 帖子、推算的北京时间生效窗口、适用范围与历史日历。

- **无需 X API Token**，不抓取 X，不需要登录。
- 一次采集即可拿到约 90 天的完整事件历史与当日类型。
- 这是第三方页面，非 OpenAI 官方；数据以 Tibo 的公开发言为准。

> 说明：社区另有开源项目 `orange90/tibo_reset_reminder_skill`（一个 Agent Skill，附带公共 Feed）。经实测其公共 Feed **已失效**（最后一次成功为 2026-08-23，连续失败 28594 次），因此本项目未直接复用它，而是自建采集与预测链路，仅参考其领域思路。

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
├── tests/            # 标准库单元测试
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
2. **中位剩余时间**：把条件概率达到 50% 的时刻作为预测基准日，避免被个别超长间隔（如 19 天）拉偏。
3. **时段模型**：Tibo 多在太平洋时间傍晚（16:30–21:30）按下重置按钮，对应**北京时间次日早上**——
   夏令时 `07:30–12:30`，冬令时 `08:30–13:30`。预测日会收敛到这个窗口。

若数据源显示**已有等待生效的重置**，则直接采用 Tibo 公布的窗口，标记为「已宣布 · 高置信」。

### 局限性

- 重置间隔波动很大（历史标准差约 ±4.5 天），且常出现「连续多日重置」的爆发期，因此概率是**参考值**，不是承诺。
- 只覆盖约 90 天历史；样本量不足时不给预测。
- 无法预知 Tibo 未公布的计划性重置（如大版本发布、里程碑庆典）。

---

## 界面设计

前端严格遵循 **DNDL v1.0（DreamNight Design Language）**：

- 直角几何（`border-radius: 0`），不使用圆角卡片与胶囊按钮；
- 大面积品牌实色色块（预测块用品牌 Teal），文字用语义色 `--dn-text-on-color` 保证对比度；
- 表达性排版：Display 300 字重、Kicker 大写加字距；
- 层级用阴影表达（仅在 hover 上浮），顶部导航用 Acrylic 材质并有不透明回退；
- 动效解释状态变化，支持 `prefers-reduced-motion`，刷新时不重播整页入场动画。

设计令牌来自 `public/vendor/dndl/`，未修改任何品牌原始色值。

---

## 免责声明

本项目是第三方监测工具，**与 OpenAI 无关**。所有预测均为基于公开历史的经验推断，请以 Tibo 的官方发言与你在 Codex 内的实际用量为准。

---

## 相关项目

- [dreamnight-portal](https://github.com/dreamnight16/dreamnight-portal) — 收录本项目的个人门户
- [dreamnight-design](https://github.com/dreamnight16/dreamnight-design) — DNDL v1.0 品牌规范

---

## 许可

[MIT](LICENSE)

---

<div align="center">

**Language / 语言 / 言語**

[**English**](README.md) | [**简体中文**](README.zh-CN.md) | [**繁體中文**](README.zh-Hant.md) | [**日本語**](README.ja.md)

</div>
