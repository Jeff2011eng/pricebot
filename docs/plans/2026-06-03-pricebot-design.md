# PriceBot 电商比价工具设计

**目标**

构建一个可直接运行的命令行工具与本地演示网页，用于按关键词批量采集淘宝与 1688 商品信息，清洗去重后进行横向对比、趋势分析与性价比推荐标注，并支持本地 SQLite 历史追踪。

---

## 范围与非目标

**范围**

- 平台：淘宝、1688
- 输入：单关键词或关键词列表（批量）
- 采集字段：商品名称、价格、销量、店铺评分、店铺名、商品链接、商品主图（可选）、平台侧商品 ID（num_iid）
- 处理：清洗、去重、价格排序、横向对比、性价比推荐标注
- 趋势：基于本地 SQLite 的多次运行快照生成价格趋势
- 输出：CSV/JSON 导出、静态 HTML 报告（含图表）、本地演示网页（输入关键词现场运行采集）

**非目标**

- 大规模分布式采集、账号池与多机代理调度
- 生产级并发与多用户隔离（网页仅本地演示）
- 复杂同款识别（先提供可解释的“近似聚类”实现）

---

## 数据获取策略（混合）

### 优先：复用现有网关 API

通过你现有项目提供的 Onebound 网关调用：

- Base URL：`{ONEBOUND_BASE_URL}/v1`
- 鉴权：`Authorization: Bearer {ONEBOUND_API_KEY}`
- 端点：
  - `GET /taobao/item-search`
  - `GET /taobao/item-detail`
  - `GET /1688/item-search`
  - `GET /1688/item-detail`

### 兜底：Playwright 浏览器自动化（可选）

- 当网关不可用（401/402/403/429/5xx）、返回结构异常、或字段不足时启用兜底采集
- 采用本地 `storage_state.json`（由 `pricebot auth` 生成）复用登录态
- 节流策略：限制并发、随机等待、指数退避重试、分页提前停止

---

## 组件架构

### 模块划分

- `pricebot/providers/`
  - `onebound_gateway.py`：淘宝/1688 搜索与详情的 HTTP 客户端与解析适配
  - `playwright_fallback.py`：可选兜底采集（搜索页解析）
- `pricebot/core/`
  - `models.py`：`Product`、`RunResult` 等标准数据结构
  - `normalize.py`：标题归一化、token 化
  - `dedupe.py`：同平台与跨平台去重/同款近似聚类
  - `score.py`：性价比评分与推荐标注
  - `pipeline.py`：执行编排（采集→清洗→去重→入库→导出→报告）
- `pricebot/store/`
  - `sqlite.py`：SQLite schema、写入快照、查询趋势数据
- `pricebot/report/`
  - `html_report.py`：生成静态 HTML（ECharts，数据内嵌为 JSON）
  - `export.py`：CSV/JSON 导出
- `pricebot/cli.py`：命令行入口（run/auth/report）
- `pricebot/web/`
  - `app.py`：FastAPI（触发采集、状态查询、静态资源）
  - `static/`：演示网页静态文件（输入关键词、展示表格/图表、轮询任务状态）
  - `sample/`：示例输入/示例结果（初始化可直接查看）

### 数据流

1. CLI/Web 接收关键词、平台选择、limit、输出目录等参数
2. Provider 拉取分页数据（直到到达 limit 或无更多）
3. 解析与标准化为 `Product` 列表
4. 清洗（价格/销量/评分类型、空值处理、异常值处理）
5. 去重与同款聚类（生成 cluster_id）
6. 评分与推荐标注（生成 value_tag、score）
7. 写入 SQLite 快照
8. 生成导出文件与 HTML 报告
9. Web 返回运行结果与报告地址

---

## 数据模型（核心字段）

`Product`

- `platform`: `"taobao" | "1688"`
- `keyword`: 本次采集关键词
- `title`: 商品标题
- `price`: `float`
- `sales`: `int | None`
- `shop_name`: `str | None`
- `shop_rating`: `float | None`（统一到 0-5）
- `url`: `str`
- `img_url`: `str | None`
- `raw_id`: `str | None`（优先 num_iid）
- `captured_at`: `datetime`
- `cluster_id`: `str`（同款簇 id）
- `score`: `float`
- `value_tag`: `str`

---

## 清洗去重与同款聚类

### 同平台去重

优先使用 `platform + raw_id` 去重；缺失时用：

- `platform + normalize(title) + shop_name + round(price, 2)`

### 跨平台同款聚类（简化可解释版本）

- 计算 `normalize(title)` 后的 token 集合
- 用 Jaccard 相似度进行近似聚类（阈值可配置，默认 0.55）
- 输出 `cluster_id`，用于横向对比与趋势图

---

## 性价比推荐标注

采用可配置的加权打分：

- `price_rank`（越低越好，反向）
- `sales_rank`（越高越好）
- `rating_rank`（越高越好）
- 默认权重：`price 0.5 / sales 0.3 / rating 0.2`

推荐标注：

- Top 5%：`推荐`
- Top 20%：`性价比高`
- 其余：`一般`
- 价格异常或评分极低：`不推荐`（可配置）

---

## 可视化与报告

报告采用静态 HTML + ECharts（CDN 引入）：

- 图 1：不同平台价格分布（箱线图或散点/分位区间）
- 图 2：Top N 低价商品柱状图（按平台分色）
- 图 3：趋势折线图（按 cluster_id 或 raw_id 的历史价格）

---

## Web 演示形态（本地）

- FastAPI 提供：
  - `POST /api/run`：提交任务，返回 `job_id`
  - `GET /api/jobs/{job_id}`：查询进度与结果
  - `GET /reports/{job_id}.html`：查看报告
  - `GET /`：演示网页（静态资源）
- 前端：
  - 输入关键词、平台选择、limit
  - 点击运行后轮询 job 状态
  - 完成后展示表格与图表，并提供报告链接

