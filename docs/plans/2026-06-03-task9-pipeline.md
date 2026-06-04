# Task9 Pipeline Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use subagent-driven-development to implement this plan task-by-task.

**Goal:** 新增 core/pipeline.py 与 CLI run 命令，跑完整抓取/清洗/去重聚类/打分入库与导出，并补充 pipeline 冒烟测试。

**Architecture:** CLI 解析参数构造 PipelineConfig，run_pipeline 负责：抓取各平台数据 → 清洗/聚类/打分 → 写入 SqliteStore → 导出 json/csv/html。

**Tech Stack:** Python 3.9, typer, sqlite3, dataclasses, pytest

---

### Task 1: 新增 pipeline 配置与主函数

**Files:**
- Create: `pricebot/core/pipeline.py`

**Step 1: 写一个最小的 pipeline 模块骨架**
- 定义 `PipelineConfig`（dataclass）：`platforms: list[str]`、`limit: int = 200`、`out_dir: str`、`db_path: str = "pricebot.db"`、`jaccard_threshold: float = 0.55`
- 定义 `run_pipeline(keyword: str, config: PipelineConfig) -> list[Product]`，先返回空列表（后续补全）

**Step 2: 填充抓取 + 处理流水线**
- `with OneboundGatewayClient.from_env() as client:`
- 对 `config.platforms`：`OneboundProvider(client=client, platform=platform).search(keyword, limit=config.limit)` 并聚合
- 依次调用 `clean_products` → `dedupe_and_cluster(jaccard_threshold=config.jaccard_threshold)` → `score_and_tag`
- 返回 products

**Step 3: 增加 SQLite 写入**
- `store = SqliteStore(config.db_path)`；`store.init()`
- `run_id = store.create_run(keyword, config.platforms, config.limit)`
- `store.insert_products(run_id, products)`
- 成功：`store.finish_run(run_id, "success")`
- 失败：`store.finish_run(run_id, "error", error=str(e))` 并重新抛出

**Step 4: 增加导出**
- `out_dir = Path(config.out_dir)`；`out_dir.mkdir(parents=True, exist_ok=True)`
- 写 `products.json`：`write_json(products, out_dir / "products.json")`
- 写 `products.csv`：`write_csv(products, out_dir / "products.csv")`
- 生成 `trend_points = store.query_trend(keyword, days=30)` 并 `render_report_html(keyword, products, trend_points)`
- 写 `report.html`

---

### Task 2: CLI 增加 run 命令

**Files:**
- Modify: `pricebot/cli.py`

**Step 1: 新增 run 命令与参数**
- 命令：`pricebot run --keyword xxx --platform taobao,1688 --limit 200 --out out --db pricebot.db`
- 解析平台：按 `,` split，strip，过滤空字符串
- 构造 `PipelineConfig(platforms=..., limit=..., out_dir=..., db_path=...)`
- 调用 `run_pipeline(keyword, config)`，并打印 `len(products)` 作为关键输出

---

### Task 3: pipeline 冒烟测试

**Files:**
- Create: `tests/test_pipeline_smoke.py`

**Step 1: 写 failing test（先写断言，再补 FakeClient）**
- 使用 `tmp_path`：`db_path = tmp_path / "pricebot.db"`；`out_dir = tmp_path / "out"`
- monkeypatch `pricebot.core.pipeline.OneboundGatewayClient.from_env` 返回 FakeClient
- 调用 `run_pipeline("kw", PipelineConfig(platforms=["taobao","1688"], limit=2, out_dir=str(out_dir), db_path=str(db_path)))`
- 断言 products 非空
- 断言 out_dir 下生成 `products.json`、`products.csv`、`report.html`

**Step 2: 实现 FakeClient**
- 支持 `__enter__/__exit__` 以兼容 `with ... as client`
- 实现 `taobao_item_search`、`alibaba_1688_item_search` 返回可解析 `items` 列表（title/price/sales/pic_url/num_iid）
- 返回至少 1 条有效商品

---

### Task 4: 验证

**Step 1: 运行 pytest**
- Run: `pytest -q`
- Expected: 全部 PASS

