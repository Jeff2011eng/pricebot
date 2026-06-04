from __future__ import annotations

import importlib
import time


def test_web_run_creates_job_and_jobs_endpoint_returns_status(monkeypatch, tmp_path):
    monkeypatch.setenv("PRICEBOT_REPORTS_ROOT", str(tmp_path / "reports"))

    import pricebot.web.app as app_mod

    importlib.reload(app_mod)

    def fake_run_pipeline(keyword, config):
        from pathlib import Path

        out_dir = Path(config.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "report.html").write_text("<!doctype html><html></html>", encoding="utf-8")
        return []

    monkeypatch.setattr(app_mod, "run_pipeline", fake_run_pipeline)

    from fastapi.testclient import TestClient

    client = TestClient(app_mod.app)
    r = client.post(
        "/api/run",
        json={"keyword": "kw", "platforms": "taobao", "limit": 1, "jaccard_threshold": 0.55},
    )
    assert r.status_code == 200
    job_id = r.json()["job_id"]

    deadline = time.time() + 2.0
    last = None
    while time.time() < deadline:
        r2 = client.get(f"/api/jobs/{job_id}")
        assert r2.status_code == 200
        data = r2.json()
        last = data
        if data["status"] in {"success", "error"}:
            break
        time.sleep(0.01)

    assert last is not None
    assert last["job_id"] == job_id
    assert last["status"] == "success"
    assert last["report_url"] == f"/reports/{job_id}/report.html"

