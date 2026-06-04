# Onebound Gateway (Task3) Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 在 pricebot 中实现 Onebound 网关 HTTP 客户端与最小单测，满足环境变量读取、统一鉴权头、错误状态码映射与 items 结构兼容解析要求。

**Architecture:** 新增 `pricebot/providers/onebound_gateway.py` 提供 `OneboundGatewayClient`（基于 httpx.Client），内部统一拼接 `{base_url}/v1/...` 访问网关端点；同文件内定义网关异常；提供 items 兼容解析函数用于后续 Provider 层复用。新增单测验证 env 读取与解析函数行为，不进行真实网络请求。

**Tech Stack:** Python, httpx, pytest

---

### Task 1: 添加 httpx 依赖

**Files:**
- Modify: `/Users/jeff/Desktop/python/pricebot/pyproject.toml`

**Step 1: 写失败用例（可选）**

无需新增用例，后续 import 即可验证依赖存在。

**Step 2: 更新依赖**

在 `[project.dependencies]` 中加入 `httpx`。

**Step 3: 运行测试验证**

Run: `pytest -q`
Expected: PASS

---

### Task 2: 新增 Onebound 客户端与异常

**Files:**
- Create: `/Users/jeff/Desktop/python/pricebot/pricebot/providers/__init__.py`
- Create: `/Users/jeff/Desktop/python/pricebot/pricebot/providers/onebound_gateway.py`

**Step 1: 写失败用例**

在 `tests/test_onebound_client_unit.py` 中引入 `OneboundGatewayClient` 与 items 解析函数。

**Step 2: 实现最小代码**

实现：
- `OneboundGatewayClient.from_env()`：读取 `ONEBOUND_API_KEY`（缺失抛 `ValueError`）与 `ONEBOUND_BASE_URL`（默认 `https://onebound.vercel.app`）
- 统一请求头：`Authorization: Bearer {api_key}`
- 内部请求方法：对 401/402/403/429/5xx 抛自定义异常
- 四个 API 方法：
  - `taobao_item_search(...)` -> `GET /v1/taobao/item-search`
  - `taobao_item_detail(...)` -> `GET /v1/taobao/item-detail`
  - `alibaba_1688_item_search(...)` -> `GET /v1/1688/item-search`
  - `alibaba_1688_item_detail(...)` -> `GET /v1/1688/item-detail`
- items 兼容解析函数：支持 list 与 `{"item": [...]}` 两种形态

**Step 3: 运行测试验证**

Run: `pytest -q`
Expected: PASS

---

### Task 3: 单测覆盖关键行为

**Files:**
- Create: `/Users/jeff/Desktop/python/pricebot/tests/test_onebound_client_unit.py`

**Step 1: 覆盖缺 key 抛错**

断言 `OneboundGatewayClient.from_env()` 在缺少 `ONEBOUND_API_KEY` 时抛出 `ValueError`。

**Step 2: 覆盖 base_url 默认值与读取**

断言默认 `base_url == "https://onebound.vercel.app"`；设置 `ONEBOUND_BASE_URL` 后断言读取到环境变量值。

**Step 3: 覆盖 items 结构兼容函数**

断言输入为 list 时返回原 list；输入为 `{"item": [...]}` 时返回展开后的 list。

**Step 4: 运行测试验证**

Run: `pytest -q`
Expected: PASS

