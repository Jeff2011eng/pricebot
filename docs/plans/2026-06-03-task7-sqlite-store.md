# Task7 SQLite Store Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 新增 `SqliteStore`，用 sqlite3 标准库持久化 runs/products，并提供趋势聚合查询。

**Architecture:** `SqliteStore` 负责初始化 schema、写入 runs/products、更新 run 状态；`query_trend` 以该 keyword 最新 `captured_at` 为基准回溯 days 天，用 SQL 聚合按天与 cluster 统计价格区间与均价。

**Tech Stack:** Python sqlite3（stdlib）, pytest

---

### Task 1: 新增 SQLite store 模块

**Files:**
- Create: `/Users/jeff/Desktop/python/pricebot/pricebot/store/__init__.py`
- Create: `/Users/jeff/Desktop/python/pricebot/pricebot/store/sqlite.py`

**Step 1: 写失败测试**

见 Task 2。

**Step 2: 实现最小可用代码**

- `SqliteStore(db_path)`：内部 `_connect()` 每次操作打开连接，启用 `foreign_keys`
- `init()`：创建表 `runs/products` 与索引
- `create_run(keyword, platforms, limit)`：插入 runs，返回自增 id
- `insert_products(run_id, products)`：事务内批量插入 products
- `finish_run(run_id, status, error=None)`：更新 finished_at/status/error
- `query_trend(keyword, days)`：以 `MAX(captured_at)` 为基准回溯 days 天并聚合

---

### Task 2: 新增单测覆盖写入与趋势查询

**Files:**
- Create: `/Users/jeff/Desktop/python/pricebot/tests/test_sqlite_store.py`

**Step 1: 写失败测试**

- 建临时 db，`init()` 后能 `create_run/insert_products/finish_run`
- 插入跨日期/跨 cluster 数据
- `query_trend(keyword, days)` 返回窗口内聚合点，字段至少包含 `date, cluster_id, min_price, max_price, avg_price`

**Step 2: 运行测试确认失败**

Run:

```bash
pytest -q
```

Expected: FAIL（模块不存在或方法未实现）。

**Step 3: 完成实现并让测试通过**

**Step 4: 运行测试确认通过**

Run:

```bash
pytest -q
```

Expected: PASS。
