# Web Demo Jobs Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 在本地 FastAPI web 中提供“输入关键词→后台跑 pipeline→轮询状态→展示报告链接”的演示闭环。

**Architecture:** 新增内存 JobStore（dict + Lock）记录 job 状态，`POST /api/run` 创建 job 并以后台线程执行 `run_pipeline` 写入 `reports/{job_id}/`，`GET /api/jobs/{job_id}` 轮询获取状态与 `report_url`。挂载 `/reports` 静态目录暴露生成的报告文件；前端页面提供表单与轮询展示。

**Tech Stack:** FastAPI, Starlette StaticFiles, threading, pytest, vanilla HTML/JS/CSS

---

### Task 1: 新增 Web API 的最小单测（先写 failing test）

**Files:**
- Create: `tests/test_web_jobs_api.py`

**Step 1: 写 failing test**

```python
from __future__ import annotations

from fastapi.testclient import TestClient


def test_web_run_creates_job_and_jobs_endpoint_returns_status(monkeypatch, tmp_path):
    from pricebot.web.app import app

    client = TestClient(app)
    r = client.post("/api/run", json={"keyword": "kw", "platforms": "taobao", "limit": 1, "jaccard_threshold": 0.55})
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    r2 = client.get(f"/api/jobs/{job_id}")
    assert r2.status_code == 200
    data = r2.json()
    assert data["job_id"] == job_id
    assert data["status"] in {"queued", "running", "success", "error"}
```

**Step 2: 运行测试确认失败**

Run: `pytest tests/test_web_jobs_api.py -q`
Expected: FAIL（接口未实现）

---

### Task 2: 实现后端 API、JobStore、线程执行与 /reports 挂载

**Files:**
- Modify: `pricebot/web/app.py`

**Step 1: 定义 REPORTS_ROOT 与 StaticFiles 挂载**

```python
from pathlib import Path

_reports_root = Path("/Users/jeff/Desktop/python/pricebot/reports")
_reports_root.mkdir(parents=True, exist_ok=True)
app.mount("/reports", StaticFiles(directory=_reports_root), name="reports")
```

**Step 2: 定义 Job 状态结构与内存 JobStore**

```python
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock

@dataclass
class Job:
    job_id: str
    status: str
    created_at: str
    started_at: str | None
    finished_at: str | None
    error: str | None
    report_url: str | None

_jobs_lock = Lock()
_jobs: dict[str, Job] = {}
```

**Step 3: 实现 POST /api/run**

```python
from pydantic import BaseModel
import uuid
import threading
from pricebot.core.pipeline import PipelineConfig, run_pipeline

class RunRequest(BaseModel):
    keyword: str
    platforms: str = "taobao,1688"
    limit: int = 200
    jaccard_threshold: float = 0.55

class RunResponse(BaseModel):
    job_id: str

@app.post("/api/run", response_model=RunResponse)
def api_run(req: RunRequest) -> RunResponse:
    job_id = uuid.uuid4().hex
    ...
    threading.Thread(target=_run_job, args=(job_id, req), daemon=True).start()
    return RunResponse(job_id=job_id)
```

**Step 4: 实现线程执行 _run_job 与 GET /api/jobs/{job_id}**

- `_run_job` 更新状态 queued→running→success/error
- out_dir: `_reports_root / job_id`
- db_path: `out_dir / "pricebot.db"`
- success 时设置 `report_url = f"/reports/{job_id}/report.html"`

**Step 5: 跑单测确认通过**

Run: `pytest tests/test_web_jobs_api.py -q`
Expected: PASS

---

### Task 3: 更新前端页面（表单 + 轮询 + 结果展示）

**Files:**
- Modify: `pricebot/web/static/index.html`
- Modify: `pricebot/web/static/app.js`
- Modify: `pricebot/web/static/styles.css`

**Step 1: index.html 增加表单与展示区域**

- keyword 输入框（必填）
- platforms 输入框（默认 taobao,1688）
- limit、jaccard_threshold 输入
- 运行按钮
- job 状态、error、report 链接区域

**Step 2: app.js 实现提交与轮询**

- submit → POST `/api/run`
- 轮询 GET `/api/jobs/{job_id}`，成功/失败停止

**Step 3: styles.css 补充基础布局**

---

### Task 4: 全量验证

**Step 1: 运行 pytest**

Run: `pytest -q`
Expected: 全部 PASS

