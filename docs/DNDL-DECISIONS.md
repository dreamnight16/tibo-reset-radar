# DNDL 3.0 迁移决策

Tibo Reset Radar 的前端视觉迁移记录。固定层（tokens / 实现 / 脚本 / 字体）不在本仓库修改，页面层只消费 3.0 语义 Token 与组件。

## 固定层

来源：`dreamnight-design` main `3c4937b`（DNDL 3.0.0-rc.1，契约冻结版）。

| 文件 | SHA-256 |
| --- | --- |
| `public/vendor/dndl3/tokens.css` | `4EF3408F9D963FAD079021F6390D08DB88DDE42802431A79C843B1D48679C087` |
| `public/vendor/dndl3/dndl.css` | `0313E4BCD9BFA0AACF10AB3C6A98B552AA882D76197F404E6A707D3C534DEA70` |
| `public/vendor/dndl3/js/dndl.js` | `8005C6BC55CF3697045D6C6D3EBCF8331351B33C98412F987BC7B9C6D48C76A6` |

`assets/fonts` 四个子集字体原样复制，保持 CSS 中的相对路径。复制后未手改任何数值。

## D-01 外壳：d3-app + rail + topbar + page

- `body.d3-app`，rail 五个锚点（预测 / 状态 / 时间线 / 台账 / 依据），topbar 五个入口与主题切换按钮；页脚四栏（说明、当前快照、索引、项目）。
- 页面布局类使用 `rr-` 前缀，只写 `var(--d3-*)`；没有页面级 `!important`，不覆盖固定层组件。
- 保留 `data-product="lab"`；移除 2.0 的 `data-expression`（3.0 不再使用表达层）。
- 依据：DNDL 3.0 外壳与产品独立信息架构（AGENTS.md「消费」与「硬规则」）。

## D-02 9px 陷阱：品牌副标题与顶栏导航

固定层在顶栏有 9px 的 `.d3-topbar__brand span`，窄屏还有 8px 的 `.d3-topbar__link`。审计把这些文本判为 tiny（< 10px）。页面侧不修改固定层，改为：

- 品牌副标题用自有 `.rr-brand-sub`（`--d3-fs-2xs` = 10px）。
- 顶栏导航文字包进 `.rr-nav-label`（`--d3-fs-sm` = 12px）。
- rail 的旋转标签加 `aria-hidden="true"`，只作装饰；可点击数字用 `.rr-rail-num` 撑到 44×28，满足点击区下限。

## D-03 事件行高度 48px

审计的控件高度白名单是 28 / 32 / 40 / 48（±1）。事件行是可展开按钮，原实现 52px 被判 controls 违规。改为 `min-height: 48px`，内边距收到 `--d3-space-2`，行内日期、类型、chevron 仍单行可读。1440 与 390 均复测通过。

## D-04 类型标签的前景色

`.rr-tag--quota_reset` 采用 ink 底，文字需要纸面色。3.0 没有 `--d3-bg`，首版误用该变量导致回退为继承黑字，黑底黑字对比度 1.0。改为 `color: var(--d3-surface)`：paper 深底浅字、terminal 浅底深字，两种主题均通过。

## D-05 30 天时间带

30 列是数据本身（每天一格），窄屏不折叠列。时间带在自身容器内 `overflow-x: auto` 横向滚动，页面不产生横向溢出；轴标签保留等宽数字。

## D-06 空态与错误态

- 空态：`/api/view` 返回零样本视图时，预测面板显示「样本不足，暂不给出窗口」，概率与时间带留空，事件账本显示「暂无事件记录」，页脚轮询 0 次。空态 JSON 由真实引擎 `engine.build_view(store.DEFAULT_STATE)` 生成后喂给静态 mock，不写入仓库、不伪造事件。
- 错误态：`/api/view` 失败时清空所有数值与事件，显示连接失败与重试；不会保留上一次响应。
- 截图：`docs/screenshots/empty-1440.png`、`docs/screenshots/error-1440.png`。

## D-07 业务逻辑不动

`public/app.js`、`app/`、`api/`、采集与评测脚本、测试断言均未改。迁移只涉及 `public/index.html` 的结构与类名、`public/style.css` 的页面样式，以及固定层 vendor 的替换与截图。`data/state.json` 不在版本控制内。

## D-08 2.0 vendor 删除

`public/vendor/dndl/` 整体删除：LICENSE、tokens.json、css/dndl.css、js/dndl.js 与 assets/fonts（DelaGothicOne.ttf 2.4MB、MPLUSRounded1c ×4、NotoSansJP/SC、mono.woff2、ZenMaruGothic ×2）。页面中不再出现 `--sys-*`、`--dn-*` 或 `data-expression` 的引用；`DNDL.motion.expand` 保留用于展开/收起状态动画，并在 `prefers-reduced-motion` 下归零。

## D-09 不适用项

- 本项目无前端构建步骤，Python 直接服务 `public/index.html`，因此不涉及 Astro / esbuild 构建桥。
- 本项目没有地图或地理数据；原「地图/点位」类需求不适用。

## 验收证据

| 项目 | 结果 |
| --- | --- |
| DNDL 审计 1440×900 | `F:\dev\audit\dndl3-migration\tibo-audit-1440.json`，paper+terminal 2 条，tiny/contrast/radius/tap/overflowX/gradient/backdrop/controls/errors 全 0，pass=true |
| DNDL 审计 390×844 | `F:\dev\audit\dndl3-migration\tibo-audit-390.json`，同上全 0，pass=true |
| 截图 | `docs/screenshots/`：main-1440、main-390、detail-1440（键盘展开，焦点环 2px）、empty-1440、error-1440；CDP reduced-motion |
| Python 编译 | `python -m compileall -q app api tests` → 0 |
| 单元/回归测试 | `python -m unittest discover -s tests -v` → 33 tests OK，EXIT 0 |

截图取自当前构建（本地服务 4402 + 静态 mock 4403/4404），1440×900 与 390×844，`prefers-reduced-motion: reduce`，未做后期拼接。
