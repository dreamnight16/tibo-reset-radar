**语言：** [English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-Hant.md) | [日本語](README.ja.md)

# Tibo Reset Radar

<img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+"> <img src="https://img.shields.io/badge/dependencies-zero-brightgreen" alt="Zero dependencies"> <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License"> <img src="https://img.shields.io/badge/site-reset.dreamnight.net.cn-59AAA5" alt="Site">

一个第三方仪表盘与统计预测工具，用于追踪 Tibo（[Thibault Sottiaux](https://x.com/thsottiaux)，OpenAI Codex 产品负责人）公开宣布的 Codex 额度重置。项目读取聚合其公开 X 帖子的第三方页面，分类重置事件，并估计下一次额度重置的概率与时间窗口。它不是 OpenAI 的产品，与 OpenAI 没有关联。

生产站点：<https://reset.dreamnight.net.cn>（2026-12-20 请求返回 HTTP 200）。

<img src="docs/screenshots/dndl4/tibo-1440.png" alt="Tibo Reset Radar 1440 px 仪表盘：ink 顶栏、90 天统计、下次重置预测与当前状态面板" width="100%">

*1440 px 仪表盘（DNDL 4.0 构建）。页头显示数据源状态与刷新按钮；预测面板与当前状态并列，并保留置信标签。*

## 功能

| 功能 | 行为 |
| --- | --- |
| 来源采集 | 读取第三方页面 AIHOT · Tibo Reset Monitor。本地模式由后台任务每 5 分钟轮询；生产环境（Vercel）按需抓取，单实例缓存 5 分钟，并带边缘缓存（见[更新与缓存行为](#更新与缓存行为)）。 |
| 事件分类 | 按日期区分 `quota_reset`、`reset_card` 以及来源标注的推断事件 `inferred_reset` / `inferred_card`。推断事件不计入已确认重置样本。 |
| 概率预测 | 基于已确认重置间隔的对数正态拟合，给出 24 小时、48 小时、72 小时和 7 天内发生下一次重置的条件概率。 |
| 窗口预测 | 将预测日期收敛到北京时间窗口（美国夏令时期间为 07:30–12:30，其余时间为 08:30–13:30）；若来源已公布尚未生效的窗口，则直接使用该窗口。 |
| 留出评估 | `tools/evaluate_forecast.py` 按时间顺序回放预测器，输出样本数、经验基线、Brier 与 MAE 分数以及 bootstrap 区间。内置快照样本少于 30 条，数值仅作描述，不构成准确率声明。 |
| 仪表盘 | 静态前端，展示预测、当前状态、90 天统计、30 天时间线、来源事件日志与原始帖子链接。 |
| 极简运行 | 仅依赖 Python 3.11+ 标准库；前端为原生 HTML/CSS/JS，无构建步骤、无第三方包。 |

## 数据来源

数据来自第三方聚合页面 **AIHOT · Tibo Reset Monitor**（<https://aihot.news/codex-reset>）。该页每 10 分钟更新，汇总 Tibo 的公开 X 帖子、推断的北京时间生效窗口、适用对象以及历史日历。

- 不需要 X API Token，不抓取 X，不登录。
- 单次抓取返回约 90 天的历史事件及按日事件类型；模型读取 feed 中最多 120 天的历史。
- 该页面为第三方页面，不是 OpenAI 官方页面；以 Tibo 的公开表述为准。

## 快速开始

需要 Python 3.11+，无第三方依赖。

```bash
# 启动本地服务（默认 http://127.0.0.1:8787）
python -m app.main

# 轮询一次并打印预测摘要
python -m app.main --once

# 离线：使用本地缓存输出预测
python -m app.main --predict

# 指定端口
python -m app.main --port 9000

# 运行测试
python -m unittest discover -s tests -v

# 用内置快照复现滚动评估
python tools/evaluate_forecast.py
```

Windows 可运行 `run.bat`，macOS / Linux 可运行 `./run.sh`，然后打开 <http://127.0.0.1:8787>。

测试套件包含 33 个使用内置 fixture 的标准库测试，不访问线上来源。

## 项目结构

```
tibo/
├── app/
│   ├── main.py       # 本地入口：配置、启动服务 / 单次轮询 / 离线预测
│   ├── server.py     # 本地 HTTP 服务 + 后台轮询 + JSON API
│   ├── sources.py    # aihot.news 采集与解析（并行抓取月份）
│   ├── predict.py    # 预测引擎（对数正态间隔 + 时段模型）
│   ├── engine.py     # 事件检测与本地状态持久化
│   ├── viewapi.py    # 无状态视图构建（serverless 复用）
│   ├── store.py      # 本地 JSON 状态持久化
│   └── util.py       # HTTP、时区（Pacific/Beijing）与文本工具
├── api/              # Vercel serverless 函数（view / health / refresh）
├── public/           # 静态前端（本地服务同样提供）
├── docs/             # DNDL 对象表与当前构建截图
├── tools/            # 滚动评估（evaluate_forecast.py）
├── tests/            # 标准库单元测试 + 2026-12-06 内置快照
├── data/             # 本地运行状态（state.json，自动生成）
├── vercel.json       # Vercel 部署配置
└── config.json       # 本地配置
```

## 更新与缓存行为

**本地服务**（`app/server.py`）：后台轮询器每 5 分钟运行一次（`poll_interval` 300 秒），抓取来源，对照 `data/state.json` 检测新事件与状态变化并写入本地状态。`/api/view` 返回当前视图；`/api/health` 报告轮询健康状态与连续失败次数；`/api/refresh` 启动一次后台轮询并返回 HTTP 202。

**生产环境（Vercel）**：静态前端加 Python serverless 函数，函数不保存持久状态：

- 冷实例在请求视图时抓取来源；热实例复用缓存的视图 5 分钟（`CACHE_TTL` 300 秒）。
- HTTP 响应带 `max-age=60` 与 `s-maxage=120` 边缘缓存头。
- 事件日期在最近 48 小时内的会标记为 new。没有告警，也不保存“首次发现”状态。
- `/api/refresh` 实时刷新并返回更新后的视图，HTTP 200。
- `/api/health` 返回静态的 `{"ok": true, "runtime": "vercel-serverless"}`，不检查上游来源。
- `/api/view` 在上游抓取失败时返回 HTTP 502。

上游页面本身每 10 分钟更新。因此数据新鲜度受来源刷新间隔、热实例 5 分钟缓存以及 60/120 秒 HTTP 缓存约束；服务采用轮询，不是实时数据流。

## 部署（Vercel）

生产站点：<https://reset.dreamnight.net.cn>

静态前端（`public/`）加 Python serverless 函数（`api/`），函数复用 `app/` 中的采集与预测逻辑。

```bash
vercel deploy --prod
```

部署注意：

- 项目的 **Framework Preset 必须设为 `Other`**。若被识别为 `Python`，Vercel 会要求单一应用入口，构建失败。
- `.vercelignore` 必须排除 `main.py`、`app/main.py` 和 `app/server.py`，否则 Python 构建器会把它们误当成应用入口。
- `includeFiles` 只接受**字符串**形式的 glob（数组会被拒绝）：`app/{__init__,util,sources,predict,viewapi}.py`。
- 部署保护需要关闭（`ssoProtection: null`），否则访问站点需要登录 Vercel。

## HTTP API

| 方法 | 路径 | 本地服务 | 生产环境（Vercel） |
| --- | --- | --- | --- |
| GET | `/api/view` | 当前视图：预测、状态、统计、事件、时间线、健康信息 | 按请求构建同一视图；上游抓取失败返回 502 |
| GET | `/api/health` | 轮询健康状态，含 `poll_count` 与连续失败次数 | 静态 OK 响应，不检查上游 |
| POST | `/api/refresh` | 启动后台轮询，返回 HTTP 202 | 实时刷新并返回更新后的视图，HTTP 200 |

```bash
curl http://127.0.0.1:8787/api/view | python -m json.tool
```

## 预测模型

预测逻辑位于 `app/predict.py`：

1. **间隔分布** —— 取回看窗口内的已确认 `quota_reset` 事件，计算相邻重置的间隔，拟合对数正态分布，并对 24/48/72 小时与 7 天计算条件生存概率 `P(T ≤ elapsed + h | T > elapsed)`。
2. **中位剩余时间** —— 用二分法求条件概率达到 50% 时的已等待时间（上限 21 天），使单个长间隔不会单独决定点估计。
3. **时段窗口** —— 模型采用太平洋时间晚间发布窗口（16:30–21:30），对应美国夏令时的北京时间 07:30–12:30，其余时间 08:30–13:30，并将预测日期收敛到该窗口。
4. **公告覆盖** —— 若来源报告了已公布、尚未生效且窗口开始时间不早于 36 小时前的重置，则直接使用该窗口，进入 `announced` 模式并标注高置信。更早的待生效窗口视为过期，模型回退到统计预测并附说明，不会输出已过去日期的高置信预测。

置信标签取决于间隔数量（重置次数减一）及其离散程度：

- 已确认重置 0–2 次：不给出概率预测，低置信。
- 3–7 个间隔：低。
- 8–14 个间隔：中。
- 15 个及以上间隔：仅当总体标准差不超过 `max(1.5, 0.6 × 中位数)` 时为高，否则为中。

该标签只反映样本量与离散程度，不是校准过的概率。

## 限制

- **经验性强、噪声大。** 重置间隔高度离散：2026-12-06 快照包含 19 个间隔，总体标准差约 7.7 天（均值 6.1 天），既有连续两天重置（1 天、2 天间隔），也有 35 天间隔。概率仅供参考，不是承诺。
- **第三方转述。** 服务依赖 AIHOT · Tibo Reset Monitor，该第三方页面转述 Tibo 的公开帖子。页面结构变化、延迟或不可用都会影响仪表盘。项目并非官方项目，与 OpenAI 无关联。
- **历史较短。** feed 覆盖约 90 天（模型读取最多 120 天）。预测至少需要 3 次已确认重置；置信标签是启发式规则。
- **评估样本不足。** 滚动评估只有 16 条预测，低于脚本要求的 30 条阈值；相对基线的 Brier 差值 95% 区间包含 0，项目不声称模型优于基线。
- **只处理已公布的重置。** 只有当来源已报告待生效重置时才直接展示；Tibo 尚未公布的重置无法预知。
- **生产环境的新鲜度与功能。** 生产环境无状态、按请求抓取：没有后台轮询、不保存事件历史、没有告警；新鲜度取决于来源（10 分钟刷新）、5 分钟热缓存与 60/120 秒边缘缓存。内置滚动评估数字来自 2026-12-06 快照；2026-12-20 查看线上输出时显示为已公布的待生效窗口，当前间隔没有已确认样本。
- **时间近似。** 来源只公布日期，没有具体时刻；评估把目标重置时间近似为北京时间 12:00。

## 评估（留出、按时间顺序）

`tools/evaluate_forecast.py` 无前视地回放生产预测逻辑：

- 对前 3 次之后的每个已确认重置，以当天北京时间 12:00 为起点，且只使用日期不晚于起点的事件。
- 目标为下一次已确认重置的日期，其时间近似为北京时间 12:00。
- 基线为在同一训练间隔上估计的经验条件频率 `P(elapsed < T ≤ elapsed + h | T > elapsed)`。
- 不确定性来自对预测的配对 bootstrap：重采样 2,000 次，随机种子 `20261206`。

内置快照 `tests/fixtures/aihot_events_2026-12-06.json`（抓取于 2026-12-06 20:46 +08）：37 个事件 —— 20 次已确认重置、10 张重置卡、5 次推断重置、2 张推断卡片；19 个间隔，16 条预测。

| 指标 | 模型 | 基线 | 差值（95% CI） |
| --- | --- | --- | --- |
| 汇总 Brier（24/48/72h/7d） | 0.1861 | 0.1964 | −0.0103（−0.0519 至 +0.0327） |
| 点预测 MAE（天） | 4.000 | 4.250 | −0.250（−0.688 至 +0.188） |
| 日期完全命中 | 3/16（18.8%） | 3/16（18.8%） | — |
| 误差 1 天内 | 7/16（43.8%） | 6/16（37.5%） | — |

概率基线为经验条件频率；点预测基线为中位间隔（MAE 4.250 天）。

![按预测跨度划分的 Brier 分数与点预测误差](docs/evaluation.png)

*左：各预测跨度的 Brier 分数，模型对比经验基线。右：预测重置日期的平均绝对误差。两者均来自同一份 2026-12-06 快照（N=16）。*

中位剩余时间覆盖率 10/16 = 0.625（95% CI 0.386–0.815，目标 0.5），汇总 Brier 技能分 0.0525。脚本结论为 `INSUFFICIENT_SAMPLE`（N=16 < 30）：这些数字只描述该快照，不能证明线上准确率。

```bash
python tools/evaluate_forecast.py
python tools/evaluate_forecast.py --fetch   # 抓取新快照
```

## 设计

前端使用 **DNDL 4.0（明日方舟界面语言）**，消费 `dreamnight-design` 固定层，不改动固定层：

- `public/vendor/dndl4/` 保存从 `dreamnight-design` 分支 `dndl-4.0` 提交 `44ae52b` 复制的固定层（`tokens.css`、`dndl.css`、`js/dndl.js`、`assets/icons.svg`、`mark.svg`、`favicon.svg`、`assets/fonts`），与上游逐字节一致；旧 vendor 目录已删除。
- 页面使用 DNDL 4.0 外壳（ink 顶栏、ink 页头、paper 正文、ink 页脚）与 DNDL 组件；产品布局写在 `rr-` 类中，只消费 `var(--dndl-*)` 语义角色。
- 直角（圆角 0），三字体角色（Noto Sans SC / Saira / IBM Plex Mono），控件高度 24/30/36/44/48，无渐变、玻璃、模糊或投影；动效只解释状态，并遵循 `prefers-reduced-motion`。
- paper 为主表面，顶栏、页头和页脚为明确的 ink 表面；没有主题切换。
- 对象优先：下次重置窗口是唯一主体，预测与状态并列；统计、30 天时间线、事件台账和模型证据作为支撑（`docs/dndl-objects.md`；4.0 决策见 `docs/DNDL-DECISIONS.md`）。
- 加载、样本不足与连接失败状态会清空或保留受影响的对象的缺失状态；请求失败时不会把上一次响应留在屏幕上。
- 事件行通过带 `aria-expanded` 的按钮原地展开，切换 `hidden`；没有弹窗，Esc 收起该行并归还焦点。30 天网格保留全部 30 天，390 px 下无需横向滚动。
- 刷新时原地更新数值，不重播页面入场动效。

当前构建截图（`docs/screenshots/dndl4/`）：

- `tibo-1440.png` —— 1440 px 首屏：ink 页头、统计行、预测与状态面板。
- `tibo-full-1440.png` —— 1440 px 整页：证据面板、事件台账与 ink 页脚。
- `tibo-390.png` —— 390 px 布局：单列，无横向溢出。
- `tibo-events-1440.png` —— 原地展开的事件行。
- `tibo-loading-1440.png` —— 首次请求等待中：中性加载态与占位。
- `tibo-empty-1440.png` —— 零样本状态：不显示窗口与概率，也不显示占位事件。
- `tibo-error-1440.png` —— `/api/view` 失败：所有面板清空，提供重试，不保留旧数据。
- `tibo-menu-390.png` —— 390 px 抽屉导航。
- `docs/screenshots/before/` 保留迁移前旧设计语言的截图（1440/390）用于对比。

## 免责声明

这是一个第三方监测与预测项目，**与 OpenAI 没有隶属、认可或关联关系**。所有预测均为基于第三方来源公开历史的经验推断。请以 Tibo 的官方表述以及你在 Codex 中的实际用量为准。

## 相关

- [dreamnight-portal](https://github.com/dreamnight16/dreamnight-portal) —— 列出本项目的个人门户
- [dreamnight-design](https://github.com/dreamnight16/dreamnight-design) —— DNDL 4.0 规范

## 许可证

[MIT](LICENSE)
