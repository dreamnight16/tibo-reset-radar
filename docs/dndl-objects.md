# DNDL 2.0 对象表 — Tibo 重置雷达

本文件记录迁移时的对象审计，是页面结构的单一依据。页面不是“卡片式仪表盘”，而是一台围绕**下一次重置窗口**组织证据的监测仪：先有对象，再有属性和关系，最后才是空间。

## 主体

**下一次重置窗口**是每屏唯一主体。它回答三个问题：Tibo 是否已宣布、历史间隔给出的条件概率是多少、这个判断有多少样本与多大离散度。所有其他对象只能作为它的证据、时间背景或来源状态出现，不能抢主视觉。

## 对象表

| 对象 | 属性 | 关系 | 动作 | 空间 | 数据来源 / 空态 |
| --- | --- | --- | --- | --- | --- |
| **预测**（Forecast） | mode（announced/model）、window_label、window_start/end、due_date、phase、confidence、sample_size、median_residual_hours、probabilities(h24/h48/h72/d7)、notes | 由状态、事件、间隔样本共同决定；不独立于证据存在 | 阅读与对照；不提供“一键接受预测” | 页面主钢板（右上大窗口） | `/api/view.prediction`；样本 < 3 时不显示概率与窗口，改为明确的样本不足状态 |
| **重置事件**（Event） | date、types（quota_reset / confirmed / reset_card / inferred_reset / inferred_card）、is_new、first_seen、posts | 挂在 30 天时间轴上；是预测样本的来源；与来源动态互相印证 | 点击行内展开详情；Esc/再次点击收起 | 事件账本的一行 + 行下原位详情 | `/api/view.events`；无事件时显示“暂无事件记录” |
| **间隔样本**（Interval sample） | sample_size、intervals、median_interval_days、mean_interval_days、std_interval_days、notes | 是预测的概率与中位剩余时间的训练集；不包含 inferred 类型 | 检视分布；不提供调参控件 | 预测依据带 / 分布条 | `/api/view.prediction`；空态直接说明“暂不给出可靠预测” |
| **当前状态**（Status） | pending、window_from、window_through、record_title、card_title、scope、audience | 决定预测走 announced 还是 model 分支；与最新动态对照 | 无独立动作（状态只读） | 状态带（主预测左侧） | `/api/view.status`；未知时显示“以 Tibo 的公开发言为准” |
| **时间轴日**（Timeline day） | date、types、is_new | 把事件放进最近 30 天的节律；新事件用 spark 标记 | 无独立动作；日期与事件由相邻账本行承接 | 全宽 30 天扫描带；390 宽横向滚动，保留 30 列 | `/api/view.timeline`；全空时仍保留日期骨架，不伪造事件 |
| **最新动态**（Latest signal） | badge、text、quoted、time、url | 解释当前状态的上游原话；不替代预测 | 打开原始 X 链接 | 信号带（状态带下方） | `/api/view.latest_post`；无动态时显示“暂无抓取到的最新动态” |
| **告警**（Alert） | at、level、title、detail、link | 关联健康状态与事件异常；只在确有告警时出现 | 打开来源链接 | 页尾告警条，默认隐藏 | `/api/view.alerts`；无告警不占空间 |
| **健康与来源**（Health/source） | health.state、last_poll、last_success、last_error、consecutive_failures、poll_count、source.name/url、config.poll_interval_seconds | 为以上全部对象提供可信度背景 | 立即刷新（POST /api/refresh） | 顶部 live 状态 + 页脚证据行 | `/api/view.health/source/config`；失败时明确显示连接失败，不保留伪造数据 |

## 对象到界面

1. **报头**：产品标记、页面名字、live 状态、更新时间、刷新。它是仪表的状态灯，不是第二个主体。
2. **主预测钢板**：`RESET RADAR` 字标 + 窗口大字 + 概率阶梯。几何只使用两类：切角钢板（`--shape-cut`）与直角块；标签使用 DNDL chip 的 pill 形状。页面不引入第三种装饰性轮廓。
3. **状态带**：announced / idle / 无样本三种语义，使用 orbit 母题表达“正在等待”的静态状态。
4. **30 天扫描带**：一条连续时间带，不是 30 张卡片；桌面显示 30 列，窄屏在带内横向滚动并保留全部列。
5. **事件账本**：按日期倒序的行；点击行在原位展开属性与来源，不弹 modal，不跳页。
6. **预测依据带**：样本数、中位/平均/波动、间隔分布条、模型说明。数字与 `/api/view.prediction` 同源。
7. **页脚**：来源、轮询健康、第三方与经验推断声明。

## DNDL 2.0 约束映射

- **产品/表达**：`body data-product="lab"` + `data-expression="functional"`。使用 lab 的纸面浅色语义角色，不复制 1.0 的自定义 teal。
- **Token**：只消费 `--sys-*`、`--shape-*`、`--type-*`、`--text-*`、`--space-*`、`--elev-*`、`--motion-*`。不手改 `public/vendor/dndl/css/dndl.css`、`js/dndl.js`、`tokens.json`。
- **形状家族**：2 类——切角钢板（预测、扫描带）与直角块/行（证据、账本）；chip 只作为标签组件，不作为布局卡片。
- **母题**：2 个——spark 表示 live / new，orbit 表示等待状态。没有装饰性无限运动；不使用渐变、玻璃、模糊、内高光。
- **运动**：入场只播放一次；刷新只更新数字与条宽，不重播整页入场；事件详情用 `DNDL.motion.expand` 从被点击行展开，关闭回到同一行；`prefers-reduced-motion` 下为 1ms。
- **可读性**：正文使用 `--sys-ink` / `--sys-muted`，对比度按 DNDL 正文 ≥ 4.5 检查；焦点环使用 `--sys-focus`。

## 状态定义

| 状态 | 触发 | 页面表达 | 禁止 |
| --- | --- | --- | --- |
| loading | 首次 `/api/view` 未返回 | “读取中… / 首次采集可能需要数十秒” | 编造事件或概率 |
| announced | `prediction.mode === "announced"` | 直接显示 Tibo 窗口，标“已宣布”；概率区改为“已公布窗口，不使用历史概率” | 把 announced 说成模型预测 |
| model | `mode === "model"` 且 `sample_size >= 3` | 窗口、阶段、24/48/72h/7d 概率、样本与波动 | 把置信度标签说成校准概率 |
| insufficient | `sample_size < 3` 或无 probabilities | “样本不足，暂不给出概率”，显示 N 与阈值 3 | 显示伪造窗口或概率 |
| degraded | `health.state === "degraded"` | 顶部“数据延迟”，页脚保留上次成功时间 | 隐藏延迟 |
| error | `/api/view` 请求失败 | 顶部“无法连接本地服务”，面板显示连接失败与重试 | 保留旧数据冒充本次结果 |

## 截图与验收

| 文件 | 内容 | 验收点 |
| --- | --- | --- |
| `docs/screenshots/main-1440.png` | 1440 宽主面板 | 预测主体、时间轴、状态/证据、可读性 |
| `docs/screenshots/detail-1440.png` | 事件行原位展开 | 展开不跳页、不弹 modal、关闭回到原行 |
| `docs/screenshots/empty-1440.png` | 无本地历史样本的空态 | 明确样本不足、无概率/窗口、无伪造数据 |
| `docs/screenshots/main-390.png` | 390 宽主面板 | 无页面横向溢出；时间轴在带内滚动；关键按钮可点 |
| `docs/screenshots/error-1440.png` | /api/view 失败 | 明确连接失败与重试入口 |

截图全部来自当前构建启动后的真实页面；空态由真实 `DEFAULT_STATE` 服务器渲染，不注入伪造事件。
