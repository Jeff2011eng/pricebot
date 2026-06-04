# PriceBot 报告增强（方案 1）设计

**目标**

升级 `report.html` 为“横向对比 + 趋势分析”的可用报表页：包含平台价格分布、TopN 低价对比、按同款簇（cluster_id）的多折线趋势、以及更强的表格排序/筛选与推荐高亮；保持单文件静态 HTML 可离线打开（图表仍通过 ECharts CDN）。

---

## 输入与输出

**输入**

- `keyword: str`
- `products: list[Product]`（已清洗、去重聚类、评分完成）
- `trend_points: list[dict]`（来自 `SqliteStore.query_trend(keyword, days=30)`；按 `date + cluster_id` 聚合）

**输出**

- `report.html`：包含
  - 图 A：平台价格分布（分位区间 + 散点）
  - 图 B：TopN 低价商品柱状图（按平台分色）
  - 图 C：按 cluster_id 的多条趋势线（日均价，可选 min/max 区间）
  - 表格：支持排序（价格/销量/score）、筛选（平台/只看推荐）、高亮推荐标签

---

## 数据准备（在生成 HTML 时完成，内嵌为 JSON）

### 产品表格数据

将 `products` 规范化为 rows（前端直接渲染）：

- `title, platform, price, sales, score, value_tag, cluster_id, url`

默认排序：`price asc`，同价 `sales desc`。

### 图 A：平台价格分布

按平台分组，对每个平台采样 `prices[]`：

- 计算分位数：P10/P25/P50/P75/P90
- 同时保留散点：price 列表（可对散点做抽样上限，例如 2000 个）

ECharts 表达：

- 分位区间用自定义 series（或 boxplot）
- 散点用 scatter（x=platform index，y=price，jitter）

### 图 B：TopN 低价柱状图

从全量 products 里取 `price` 最低的 TopN（默认 N=20），输出：

- `labels[] = title (截断)` 或 `platform + short_title`
- `values[] = price`
- `platforms[]` 用于着色

### 图 C：同款簇趋势多折线

`trend_points` 当前结构：`{date, cluster_id, min_price, max_price, avg_price}`。

前端组装：

- `dates[]`：全量日期集合排序
- `series`：每个 cluster_id 一条折线，`data = [ [date, avg_price], ... ]`

为了避免线太多：

- 默认仅展示“出现次数最多/样本最多”的 TopK 个 cluster（默认 K=8），其余折叠（或不渲染）
- TopK 依据：在当前 products 中 cluster_id 的计数（更贴近本次对比）

---

## 页面结构与交互

### 页面布局

- 页头：关键词、生成时间、汇总指标（商品数、平台数、推荐数）
- 三图区域：A/B/C
- 控件条：平台筛选（多选）、仅看推荐（checkbox）、排序字段（select）
- 表格：可点击表头排序；推荐标签用 pill 样式高亮；链接新标签打开

### 交互策略（纯前端 JS）

- `window.__PRICEBOT_DATA__ = { products, trend_points, dist, topn }`
- 表格渲染函数：根据筛选/排序状态重新渲染 tbody
- 图表：初次渲染后，仅在筛选变化时重算 TopN 与分布并 setOption 更新

---

## 兼容性与失败降级

- ECharts CDN 加载失败：页面仍保留表格与导出链接（图表区域显示提示文案）
- 数据为空：显示“无可用商品数据”并避免图表报错

---

## 需要修改的代码位置

- `pricebot/report/templates/report.html`：新增 3 个 chart 容器、控件条、表格列与脚本逻辑
- `pricebot/report/html_report.py`：生成并注入更完整的 JSON 数据（products rows + trend_points），并在模板中引用
- `tests/test_report_html.py`：断言新增容器与关键字段存在，避免回归

