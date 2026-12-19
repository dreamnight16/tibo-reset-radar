# DNDL 4.0 对象表 — Tibo 重置雷达

本文件记录迁移到 DNDL 4.0（Arknights interface language）时的对象审计，是页面结构的单一依据。页面是一台围绕**下一次重置窗口**组织证据的监测仪：先有对象，再有属性和关系，最后才是空间。

## 主体

**下一次重置窗口**是每屏唯一主体。它回答三个问题：Tibo 是否已宣布、历史间隔给出的条件概率是多少、这个判断有多少样本与多大离散度。所有其他对象只能作为它的证据、时间背景或来源状态出现，不能抢主视觉。

## 对象表

| 对象 | 属性 | 关系 | 动作 | 空间 | 数据来源 / 空态 |
| --- | --- | --- | --- | --- | --- |
| **预测**（Forecast） | mode（announced/insufficient/model）、window_label、window_start/end、due_date、phase、confidence、sample_size、median_residual_hours、probabilities(h24/h48/h72/d7)、notes | 由状态、事件、间隔样本共同决定；不独立于证据存在 | 阅读与对照；不提供“一键接受预测” | 主面板：报头下方第一行左侧 1.35fr 宽面板（`dndl-panel--accent`，4px 蓝色左边条） | `/api/view.prediction`；样本 < 3 时不显示概率与窗口，改为明确的样本不足状态 |
| **重置事件**（Event） | date、types（quota_reset / confirmed / reset_card / inferred_reset / inferred_card）、is_new、first_seen、posts | 挂在 30 天时间轴上；是预测样本的来源；与来源动态互相印证 | 点击行内展开详情；Esc/再次点击收起 | 事件账本面板的一行 + 行下原位详情 | `/api/view.events`；无事件时显示“暂无事件记录” |
| **间隔样本**（Interval sample） | sample_size、intervals、median_interval_days、mean_interval_days、std_interval_days、notes | 是预测的概率与中位剩余时间的训练集；不包含 inferred 类型 | 检视分布；不提供调参控件 | 预测依据面板：样本事实四格 + 间隔分布柱 + 说明 | `/api/view.prediction`；空态直接说明“暂无确认间隔样本” |
| **当前状态**（Status） | pending、window_from、window_through、record_title、card_title、scope、audience | 决定预测走 announced 还是 model 分支；与最新动态对照 | 无独立动作（状态只读） | 主面板：预测右侧 0.65fr 窄面板；状态标记用方块而非圆环 | `/api/view.status`；未知时显示“状态尚未确定”，等待首次采集 |
| **时间轴日**（Timeline day） | date、types、is_new | 把事件放进最近 30 天的节律；新事件用外框标记 | 无独立动作；日期与事件由相邻账本行承接 | 全宽 30 列 CSS Grid 扫描带；窄屏保留 30 列，不横向滚动 | `/api/view.timeline`；全空时仍保留日期骨架，不伪造事件 |
| **最新动态**（Latest signal） | badge、text、quoted、time、url | 解释当前状态的上游原话；不替代预测 | 打开原始 X 链接 | 信号面板（左列上） | `/api/view.latest_post`；无动态时显示“暂无抓取到的最新动态” |
| **告警**（Alert） | at、level、title、detail、link | 关联健康状态与事件异常；只在确有告警时出现 | 打开来源链接 | 页尾告警面板，默认隐藏 | `/api/view.alerts`；无告警不占空间 |
| **健康与来源**（Health/source） | health.state、last_poll、last_success、last_error、consecutive_failures、poll_count、source.name/url、config.poll_interval_seconds | 为以上全部对象提供可信度背景 | 立即刷新（POST /api/refresh） | 报头右侧事实表中的 live 状态与更新时间 + 页脚运行状态栏 | `/api/view.health/source/config`；失败时明确显示连接失败，不保留伪造数据 |

## 对象到界面

1. **终端顶栏**：`mark.svg` + 项目名 + 五个页内锚点；窄屏收进抽屉。它是导航与身份，不承担主体内容。
2. **终端报头**：kicker、`RESET RADAR` 字标与导语在左；数据源/方法/性质事实表、live 状态、更新时间与刷新主按钮在右。4.0 以纸面为正文表面，深色只作为报头与页脚的带。
3. **统计条**：四张 `dndl-stat` 卡片（额度重置 / 发重置卡 / 中位间隔 / 确认样本），2px 蓝色顶边，位于报头下方。原 3.0 中它们属于状态带，4.0 提前为独立统计行，状态面板因此更聚焦。
4. **主预测面板 + 状态面板**：预测居左主位（1.35fr），状态居右（0.65fr），二者顶对齐（`align-items: start`），状态面板不拉伸到预测高度。
5. **30 天扫描带**：一条连续 30 列网格，不是 30 张卡片；每列底部日期刻度，事件类型以方块图例与垂直色块表达。
6. **事件账本 + 最新动态 + 预测依据**：左列依次为最新动态与预测依据，右列为事件账本；点击账本行在原位 `hidden` 切换展开属性与来源，不弹 modal，不跳页。
7. **页脚**：三栏（项目说明、数据源、运行状态）+ 底栏，保留第三方与经验推断声明。

## DNDL 4.0 约束映射

- **表面**：纸面 `#f5f5f5` 为默认正文表面，报头、顶栏、页脚显式 `data-surface="ink"`；页面不设 `data-theme`，不提供主题切换。
- **Token**：只消费 `--dndl-*`。不手改 `public/vendor/dndl4/{tokens.css,dndl.css,js/dndl.js,assets}`；固定层来自 `dreamnight-design` `5a03c98`。
- **形状家族**：直角面板与 1px/2px 细线；无圆角、无切角、无渐变、无投影、无毛玻璃。区分层级依靠 4px 蓝/橙色条、2px 顶边与线宽。
- **母题**：方形 live 信号、状态方块与时间轴刻度；没有装饰性无限运动。
- **运动**：只有状态变化（进度条宽度、chevron 旋转），无入场重播；`prefers-reduced-motion` 下关闭过渡。
- **可读性**：正文用 `--dndl-ink` / `--dndl-ink-secondary` / `--dndl-ink-muted`；中文不小于 12px；焦点环使用 `--dndl-focus`（2px 实线）；状态同时用文字与标记表达。

## 状态定义

| 状态 | 触发 | 页面表达 | 禁止 |
| --- | --- | --- | --- |
| loading | 首次 `/api/view` 未返回 | 状态面板中性 loading 标记；“读取中… / 首次采集可能需要数十秒”；其余面板显示“正在读取…” | 编造事件或概率，或用绿色 idle 标记冒充已确定状态 |
| announced | `prediction.mode === "announced"` | 直接显示 Tibo 窗口，标“已宣布”；概率区改为“已公布窗口，不使用历史概率” | 把 announced 说成模型预测 |
| model | `mode === "model"` 且 `sample_size >= 3` | 窗口、阶段、24/48/72h/7d 概率、样本与波动 | 把置信度标签说成校准概率 |
| insufficient | `sample_size < 3` 或无 probabilities | “样本不足，暂不给出窗口”，显示 N 与阈值 3 | 显示伪造窗口或概率 |
| degraded | `health.state === "degraded"` | 顶部“数据延迟”，页脚保留上次成功时间 | 隐藏延迟 |
| error | `/api/view` 请求失败 | 顶部“无法连接本地服务”，红色提示条 + 重试，所有面板清空 | 保留旧数据冒充本次结果 |

## 截图与验收

| 文件 | 内容 | 验收点 |
| --- | --- | --- |
| `docs/screenshots/dndl4/tibo-1440.png` | 1440 宽首屏 | 终端顶栏/报头、统计条、预测与状态双面板、时间带起始 |
| `docs/screenshots/dndl4/tibo-full-1440.png` | 1440 全页 | 预测依据、事件账本、终端页脚三栏无溢出 |
| `docs/screenshots/dndl4/tibo-390.png` | 390 宽首屏 | 无页面横向溢出、390 网格单列、按钮可点 |
| `docs/screenshots/dndl4/tibo-events-1440.png` | 事件行原位展开 | 展开不跳页、不弹 modal、Esc/再次点击可收起 |
| `docs/screenshots/dndl4/tibo-loading-1440.png` | 首次请求未返回 | 中性 loading 状态与占位文案，不显示伪造值 |
| `docs/screenshots/dndl4/tibo-empty-1440.png` | 零样本视图（真实引擎 DEFAULT_STATE） | 明确样本不足、无概率/窗口、无伪造事件 |
| `docs/screenshots/dndl4/tibo-error-1440.png` | /api/view 失败 | 明确连接失败与重试入口，所有面板清空 |
| `docs/screenshots/dndl4/tibo-menu-390.png` | 390 抽屉导航 | 关闭按钮可见、五个锚点、Esc 可关闭 |
| `docs/screenshots/before/` | 迁移前 3.0 界面（1440/390） | 仅作前后对照 |

截图全部来自当前构建的真实页面；空态由真实 `engine.build_view(store.DEFAULT_STATE)` 生成并通过临时服务提供，加载态以延迟响应模拟，不注入伪造事件。
