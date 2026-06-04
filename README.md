# PriceBot 电商比价工具

一键对比淘宝和 1688 的商品价格，找到最优选择。

---

## 解决了什么问题

做采购、选品、找货源的人，经常要反复在淘宝和 1688 之间切着看价格。人工对比几十上百个商品很费时间，而且容易漏掉便宜的。

PriceBot 把这件事自动化了：

| 问题 | PriceBot 的做法 |
|---|---|
| 两边平台来回看 | 一次搜索，同时扫淘宝和 1688 |
| 商品太多，价格范围没概念 | 自动算每个平台的平均价、最低~最高价 |
| 便宜的商品不容易发现 | 按价格+销量+评分打分，前 5% 标「推荐」 |
| 很多商品标题不同但东西一样 | 用标题相似度自动聚类，同类放一起 |
| 几天后价格变了不知道 | SQLite 存历史快照，可追踪价格变化 |
| 结果不方便发给别人 | 生成可分享的 HTML 报告（离线可打开） |

---

## 目标用户

- **跨境电商选品** — 搜索货源，对比淘宝零售价和 1688 批发价
- **采购/找供应商** — 快速了解某个品类的大致价格区间
- **个人购物决策** — 买之前扫一眼，知道什么价位合理

不需要编程知识——打开网页输入关键词就行。

---

## 快速开始

### 前置条件

- Python 3.9+
- Onebound API Key（环境变量 `ONEBOUND_API_KEY`）

### 启动 Web 服务

```bash
cd pricebot
source .venv/bin/activate
uvicorn pricebot.web.app:app --reload
```

打开浏览器访问 `http://localhost:8000`，输入关键词，点「开始比价」。

### 命令行运行

```bash
pricebot run --keyword "儿童行李箱" --platform taobao,1688 --out ./my-report
```

### 运行测试

```bash
cd pricebot
source .venv/bin/activate
pytest -v
```

---

## 数据流

```
输入关键词
    ↓
调用 Onebound API 网关搜索淘宝和 1688
    ↓
解析商品数据 → 清洗无效价格/评分
    ↓
去重（同商品只保留一条）
    ↓
标题相似度聚类（把相似的商品归组）
    ↓
加权打分（价格权重0.5 + 销量0.3 + 评分0.2）
    ↓
打标签：前5%「推荐」、前20%「性价比高」、其余「一般」
    ↓
存入 SQLite → 导出 CSV/JSON → 生成 HTML 报告
```

---

## 架构一览

```
pricebot/
├── cli.py                        # 命令行入口 (Typer)
├── core/
│   ├── models.py                 # 商品数据类 (Product)
│   ├── normalize.py              # 标题规范化 (NFKC + token 化)
│   ├── dedupe.py                 # 去重 + Jaccard 聚类
│   ├── clean.py                  # 价格/评分清洗
│   ├── score.py                  # 加权评分 + 价值标签
│   └── pipeline.py               # 主流程编排
├── providers/
│   ├── onebound_gateway.py       # Onebound API HTTP 客户端 (重试/错误处理)
│   └── onebound_provider.py      # 搜索结果解析为 Product
├── store/
│   └── sqlite.py                 # SQLite 存储 + 趋势查询
├── report/
│   ├── export.py                 # CSV/JSON 导出
│   ├── html_report.py            # HTML 报告生成
│   └── templates/report.html     # 报告模板 (Chart.js 图表)
├── web/
│   ├── app.py                    # FastAPI 异步任务服务
│   └── static/                   # 前端页面 (index.html / app.js / styles.css)
├── tests/                        # 34 个测试
├── pyproject.toml
└── setup.py
```

**核心依赖：** fastapi, httpx, typer（仅三件套），外加一个 Onebound API Key。

---

## 报告包含的内容

生成的 HTML 报告包含三个图表和一个数据表格：

### 图表

| 图表 | 问题 | 呈现方式 |
|---|---|---|
| 平台价格对比 | 哪个平台更便宜？ | 每个平台显示最低价 / 平均价 / 最高价 |
| 最低价排行 | 最便宜的是哪个商品？ | 横向柱状图 Top 15 |
| 价格段分布 | 价格集中在什么范围？ | 直方图，自动分 10 个价格段 |

### 筛选功能

- 按平台筛选（淘宝 / 1688 / 两者）
- 只看推荐（前 5% + 前 20% 的商品）
- 按价格升序 / 销量降序 / 评分降序排序

### 导出格式

- JSON (`products.json`)
- CSV (`products.csv`)
- HTML 报告（离线可打开，无需联网）

---

## 概念说明

### 价值标签 (value_tag)

加权评分后按排名打标签：

| 排名 | 标签 | 含义 |
|---|---|---|
| 前 5% | 推荐 | 综合得分最高的商品 |
| 5% ~ 20% | 性价比高 | 不错的商品 |
| 后 80% | 一般 | 其余商品 |

评分公式：`score = 0.5 × 价格(越低越好) + 0.3 × 销量(越高越好) + 0.2 × 评分(越高越好)`

### Jaccard 相似度阈值 (jaccard_threshold)

判断两个商品标题是否属于同一类。默认 0.55，值越高要求越严格、分组越细。

例：`"20寸儿童行李箱粉色"` 和 `"儿童行李箱20寸可登机"` 的 Jaccard = 3/5 = 0.6，超过 0.55 就算同类。

---

## 优化方向

### 短期

- 关键词批量搜索（换行分隔多个词）
- 同一关键词多次运行后展示历史价格趋势
- 报告页面增加截图 / PDF 下载
- 部署到服务器供团队使用

### 中期

- 接入更多平台（拼多多、京东、亚马逊）
- 图片相似度匹配（比标题更准）
- 定时监控 + 价格变动通知
- Playwright 兜底采集（API 不可用时自动切换）

### 长期

- SaaS 化：用户注册、在线提交任务
- 接入跨境电商平台（速卖通、Shopee、Lazada）
- 提供 HTTP API 供其他系统调用
