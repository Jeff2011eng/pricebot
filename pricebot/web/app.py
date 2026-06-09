from __future__ import annotations

import json
import os
import threading
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from pricebot.core.pipeline import PipelineConfig, run_pipeline

app = FastAPI()

_static_dir = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=_static_dir), name="static")

_reports_root = Path(
    os.environ.get(
        "PRICEBOT_REPORTS_ROOT",
        "/Users/jeff/Desktop/python/pricebot/reports",
    )
).resolve()
_reports_root.mkdir(parents=True, exist_ok=True)
app.mount("/reports", StaticFiles(directory=_reports_root), name="reports")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Job:
    job_id: str
    status: str
    created_at: str
    started_at: Optional[str]
    finished_at: Optional[str]
    error: Optional[str]
    report_url: Optional[str]


_jobs_lock = Lock()
_jobs: dict[str, Job] = {}


class RunRequest(BaseModel):
    keyword: str
    platforms: str = "taobao,1688"
    limit: int = 200
    jaccard_threshold: float = 0.55
    w_price: float = 0.5
    w_sales: float = 0.3
    w_rating: float = 0.2
    start_price: Optional[float] = None
    end_price: Optional[float] = None
    sort: Optional[str] = None
    shop_type_filter: Optional[str] = None
    min_discount: Optional[float] = None
    location_filter: Optional[str] = None


class RunResponse(BaseModel):
    job_id: str


class JobResponse(BaseModel):
    job_id: str
    status: str
    report_url: Optional[str] = None
    error: Optional[str] = None


def _parse_platforms(platforms: str) -> list[str]:
    return [p.strip() for p in platforms.split(",") if p.strip()]


def _set_job(job: Job) -> None:
    with _jobs_lock:
        _jobs[job.job_id] = job


def _get_job(job_id: str) -> Optional[Job]:
    with _jobs_lock:
        return _jobs.get(job_id)


def _update_job(job_id: str, **kwargs) -> None:
    with _jobs_lock:
        job = _jobs.get(job_id)
        if job is None:
            return
        for k, v in kwargs.items():
            setattr(job, k, v)


def _run_job(job_id: str, req: RunRequest) -> None:
    _update_job(job_id, status="running", started_at=_utc_now())
    out_dir = (_reports_root / job_id).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    db_path = out_dir / "pricebot.db"
    created_at = _utc_now()
    try:
        platforms = _parse_platforms(req.platforms)
        config = PipelineConfig(
            platforms=platforms,
            out_dir=str(out_dir),
            limit=req.limit,
            db_path=str(db_path),
            jaccard_threshold=req.jaccard_threshold,
            w_price=req.w_price,
            w_sales=req.w_sales,
            w_rating=req.w_rating,
            start_price=req.start_price,
            end_price=req.end_price,
            sort=req.sort,
            shop_type_filter=req.shop_type_filter,
            min_discount=req.min_discount,
            location_filter=req.location_filter,
        )
        run_pipeline(req.keyword, config)
        report_url = f"/reports/{job_id}/report.html"
        (out_dir / "meta.json").write_text(
            json.dumps({"keyword": req.keyword, "created_at": created_at}, ensure_ascii=False),
            encoding="utf-8",
        )
        _update_job(job_id, status="success", finished_at=_utc_now(), report_url=report_url)
    except Exception as e:
        _update_job(job_id, status="error", finished_at=_utc_now(), error=f"{type(e).__name__}: {e}")



@app.get("/api/health")
def api_health() -> dict[str, str]:
    return {"status": "ok"}

@app.get("/api/runs")
def api_list_runs() -> list[dict[str, str]]:
    runs: list[dict[str, str]] = []
    if not _reports_root.is_dir():
        return runs
    for entry in sorted(_reports_root.iterdir(), key=lambda e: e.name, reverse=True):
        if not entry.is_dir():
            continue
        report_file = entry / "report.html"
        if not report_file.exists():
            continue
        keyword = entry.name[:12]
        created_at = ""
        meta_file = entry / "meta.json"
        if meta_file.exists():
            try:
                meta = json.loads(meta_file.read_text("utf-8"))
                keyword = meta.get("keyword") or keyword
                created_at = meta.get("created_at", "")
            except Exception:
                pass
        if not created_at:
            try:
                created_at = datetime.fromtimestamp(
                    report_file.stat().st_mtime, tz=timezone.utc
                ).strftime("%Y-%m-%dT%H:%M:%S+00:00")
            except Exception:
                pass
        if not keyword or keyword == entry.name[:12]:
            try:
                html = report_file.read_text("utf-8", errors="replace")
                start = html.find("<h1>")
                if start != -1:
                    end = html.find("</h1>", start)
                    if end != -1:
                        kw = html[start + 4 : end].strip()
                        if kw:
                            keyword = kw
            except Exception:
                pass
        runs.append({
            "id": entry.name,
            "keyword": keyword,
            "created_at": created_at,
            "report_url": f"/reports/{entry.name}/report.html",
        })
    runs.sort(key=lambda r: r.get("created_at") or "", reverse=True)
    return runs

@app.post("/api/run", response_model=RunResponse)
def api_run(req: RunRequest) -> RunResponse:
    keyword = req.keyword.strip()
    if not keyword:
        raise HTTPException(status_code=400, detail="keyword_required")
    if not _parse_platforms(req.platforms):
        raise HTTPException(status_code=400, detail="platforms_required")

    job_id = uuid.uuid4().hex
    _set_job(
        Job(
            job_id=job_id,
            status="queued",
            created_at=_utc_now(),
            started_at=None,
            finished_at=None,
            error=None,
            report_url=None,
        )
    )
    threading.Thread(target=_run_job, args=(job_id, req), daemon=True).start()
    return RunResponse(job_id=job_id)


@app.get("/api/jobs/{job_id}", response_model=JobResponse)
def api_job(job_id: str) -> JobResponse:
    job = _get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job_not_found")
    data = asdict(job)
    return JobResponse(**data)



@app.get("/")
def index() -> FileResponse:
    return FileResponse(_static_dir / "index.html")
