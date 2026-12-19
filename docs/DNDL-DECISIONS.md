# DNDL 4.0 迁移决策

Tibo Reset Radar 的前端视觉迁移记录。固定层（tokens / 实现 / 脚本 / 资产 / 字体）不在本仓库修改，页面层只消费 4.0 语义 Token 与组件；信息架构与 API 契约保持不变。

## 固定层

来源：`dreamnight-design` 分支 `dndl-4.0`，提交 `44ae52b`（215 个 Token 角色，已移除旧别名 `--dndl-signal*` 与 `--dndl-shadow-overlay`，浮层无阴影；该提交补上了抽屉标题栏关闭按钮的透明底色）。

| 文件 | SHA-256 |
| --- | --- |
| `public/vendor/dndl4/tokens.css` | `211673D5C41E0CCF4B546F543DA29C0EF545FFD0CB921155BA00BD0A17AC8F92` |
| `public/vendor/dndl4/dndl.css` | `CDA01DD2A4ED6D01903EBDD8DBE315F8796F58C682C1B96A26F600B6B605042D` |
| `public/vendor/dndl4/js/dndl.js` | `C8F1EF54DA518A1460E7A276F2950AF12F0931C38D8F42AFB0E36B30C9631072` |
| `public/vendor/dndl4/assets/icons.svg` | `C6A77DF5D0B39CB6FB1B8E24C5A587D76E7739EDA8D99EEACB05C2939380B96B` |
| `public/vendor/dndl4/assets/mark.svg` | `81618F582BB6B98E4CD802165E7B9FC94C03370322F2F91BC2694F05E08AD8D7` |
| `public/vendor/dndl4/assets/favicon.svg` | `AA6D92781A7E2C8735AC80CBFBB49B6813B71B9A1C4FF3B4F2FA170FF60B48EB` |
| `public/vendor/dndl4/assets/fonts/noto-sans-sc-sub.woff2` | `3703DDD96FE3A7948D046B0D48BB2E55B40C806C5EC04612E0352D5182920F53` |
| `public/vendor/dndl4/assets/fonts/plex-mono.woff2` | `2BDD073C4BA28C8E97B1375F387FA5D874D85A2579AD2D83D3C1363F9BA49644` |
| `public/vendor/dndl4/assets/fonts/saira-var.ttf` | `9D050FC5A01C85F74C4257C207D50B55D1E40C37308C642F974A2C5003231DDE` |
| `public/vendor/dndl4/assets/fonts/Saira-OFL.txt` | `F2665D4718B452B3818A877191355AC884A6B9B419D35408FE7EE487E9E8F30F` |

上一版 vendor 目录已整体删除。产品页面样式 `public/style.css` 只消费 `var(--dndl-*)`，不写十六进制/rgb 颜色、不写 `!important`、不写页面级圆角与阴影。

## D-01 外壳：终端顶栏 + 终端报头 + 纸面主体 + 终端页脚

- 删除 3.0 的左侧 rail 与主题切换按钮。DNDL 4.0 以纸面为主表面，终端只作为报头/页脚的深色带：`header.dndl-topbar[data-surface="ink"]`、`header.rr-head[data-surface="ink"]` 与 `footer.dndl-footer[data-surface="ink"]`；主体区域使用纸面。
- 顶栏品牌使用 `assets/mark.svg` 与 `Tibo / Reset Radar`，保留五个页内锚点（预测 / 状态 / 时间线 / 台账 / 依据），右侧为「第三方监测」标签；窄屏（< 768px）改为菜单按钮打开 `dialog#mobile-menu.dndl-drawer`，导航链接收起在抽屉里。
- 报头改为终端深色带：左侧 kicker、`RESET RADAR` 标题与导语，右侧 数据源 / 方法 / 性质 三行事实表 + 实时状态、更新时间与刷新主按钮（`dndl-btn--primary`）。
- 页脚为三栏（项目说明、数据源、运行状态）加底栏（项目名 / 第三方监测 / DNDL 4.0）。所有产品布局类保持 `rr-` 前缀，不覆盖固定层数值。

## D-02 抽屉关闭按钮的固定层缺陷

5a03c98 中 `.dndl-drawer__head .dndl-btn` 只覆盖了 `border-color` 与 `color`，基础 `.dndl-btn` 仍带 `background: var(--dndl-surface)`，导致深色抽屉头上的关闭按钮是白底白图标。页面侧当时不改固定层，改用固定层已有的 `dndl-btn--ghost` 变体（透明底）。该缺陷已在固定层 `44ae52b` 修正（`.dndl-drawer__head .dndl-btn` 背景改为 transparent）；本仓库已同步该提交，保留 `dndl-btn--ghost` 语义不变。

## D-03 控件与标签

- 可点击事件行是展开按钮，`min-height: 48px`，与 4.0 控件高度档位一致；`rr-more`、内联重试使用 30/36px `dndl-btn--sm`。
- 类型标签 `.rr-tag` 只作标签不作按钮；`quota_reset` 用 ink 底 + `--dndl-ink-inverse` 文字，`confirmed` 用 success 边框，`reset_card` 用 orange-500 边框，`inferred` 用虚线边框，NEW 用 primary 实底；状态不单靠颜色表达（同时有文字标签与形状）。
- 焦点环使用固定层 `--dndl-focus`；图标使用 `assets/icons.svg` 的 `i-*` 线性图标，图标按钮均带 `aria-label`。

## D-04 30 天时间带

- 4.0 版改为 30 列 CSS Grid（`repeat(30, minmax(0, 1fr))`），窄屏不横向滚动、不折叠日期：每列保留 30 天，390px 下仍一屏可见全部列；窄屏隐藏部分刻度文字，仅显示每 5 天标签，日期仍通过每列 `aria-label` 与 `title` 可读。
- 新事件列使用 2px accent 外框 + `data-new="1"`，不只靠颜色。

## D-05 事件详情展开

- 4.0 的运行时不再提供 `DNDL.motion.expand`；页面改为原生 `[hidden]` 切换：`button.rr-event-row` 维护 `aria-expanded` 与 `aria-controls`，详情容器 `div.rr-event-detail` 维护 `aria-hidden` 与 `hidden`。
- 点击行按钮或按 Esc 收起并归还焦点；展开状态只通过 chevron 旋转与 `hidden` 切换表达，`prefers-reduced-motion` 下关闭过渡。

## D-06 加载 / 空 / 错误状态

- 加载：`#status-panel` 初始 `data-state="loading"`（中性边框与标记，不再使用绿色 idle），时间带、最新动态、间隔分布与事件记录给出「正在读取…」占位文案；只有请求成功后才写入数据。
- 空态：零样本视图由真实引擎 `engine.build_view(store.DEFAULT_STATE)` 生成，通过临时静态服务提供，不写入仓库；预测面板显示「样本不足，暂不给出窗口」，概率与事件留空。
- 错误态：`/api/view` 失败时清空统计、预测、状态、时间带、动态与事件，显示「无法连接本地服务」+ 重试；不保留旧数据。
- 四种状态截图见 `docs/screenshots/dndl4/`。

## D-07 业务逻辑与 API 不动

- `app/`、`api/`、`tools/`、`tests/`、`config.json` 与 `/api/view` 数据契约未改；`public/app.js` 只改呈现层：事件详情改用 `hidden` 切换（移除 `DNDL.motion` 依赖）、去掉链接文字里的「↗」装饰、页脚数据源行不再重复「数据源：」前缀（页脚栏目标题已表达）。
- 页面 ID 与数据绑定保持：`#predict-panel`、`#status-panel`、`#timeline`、`#events`、`#alerts-panel`、`#latest-post`、`#model-dist`、`#live-indicator` 等全部保留。

## D-08 截图与前后对照

- 迁移前（上一版设计语言，rail + paper 顶栏）截图保存在 `docs/screenshots/before/`（`tibo-1440.png`、`tibo-390.png`），用于对照，不替代当前构建截图。
- 旧 3.0 的 `docs/screenshots/*.png` 与 `docs/preview-*.png` 已移除；`docs/evaluation.png` 是评测图表，保留。
- 迁移后截图在 `docs/screenshots/dndl4/`。

## D-09 不适用项

- 本项目无前端构建步骤，Python 直接服务 `public/index.html`，不涉及 Astro / esbuild 构建桥。
- 本项目无主题切换：4.0 固定层只有纸面与终端两种表面，页面以纸面为主，终端仅用于报头与页脚，不提供切换按钮。
- 本项目没有地图或地理数据。

## 验收证据

| 项目 | 结果 |
| --- | --- |
| Python 编译 | `python -m compileall -q app api tests` → 退出码 0 |
| 单元/回归测试 | `python -m unittest discover -s tests` → 33 tests OK，退出码 0 |
| DNDL 4.0 审计 | `node F:/dev/tools/audit-dndl4.mjs F:/dev/repos/tibo-reset-radar` → ERROR 0，退出码 0 |
| 真实页面截图 | `docs/screenshots/dndl4/`：tibo-1440、tibo-full-1440、tibo-390、tibo-events-1440、tibo-empty-1440、tibo-error-1440、tibo-loading-1440、tibo-menu-390；Edge CDP 1440×900 与 390×844，字体 loaded，横向溢出 []，失败请求 []，控制台错误 [] |
| 截图对照 | `docs/screenshots/before/` 保留迁移前 3.0 页面 |

截图取自当前构建（本地服务 `127.0.0.1:8787` 提供真实 `/api/view`；空态与加载态由临时 mock 提供真实引擎空视图与延迟响应，服务已停止），未做后期拼接。
