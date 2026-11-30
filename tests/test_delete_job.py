"""DELETE /api/jobs/{job_id}: manual removal of a job's clips and source."""
import asyncio
import os

import httpx
import pytest

app_module = pytest.importorskip("app")


def _delete(job_id):
    async def _do():
        t = httpx.ASGITransport(app=app_module.app)
        async with httpx.AsyncClient(transport=t, base_url="http://testserver") as c:
            return await c.delete(f"/api/jobs/{job_id}")
    return asyncio.run(_do())


@pytest.fixture()
def dirs(tmp_path, monkeypatch):
    out, up = tmp_path / "output", tmp_path / "uploads"
    out.mkdir(); up.mkdir()
    monkeypatch.setattr(app_module, "OUTPUT_DIR", str(out))
    monkeypatch.setattr(app_module, "UPLOAD_DIR", str(up))
    monkeypatch.setattr(app_module, "jobs", {})
    return out, up


def _make_job(out, up, job_id="abc123", status="completed"):
    (out / job_id).mkdir()
    (out / job_id / "clip_1.mp4").write_bytes(b"x")
    (up / f"{job_id}_src.mp4").write_bytes(b"x")
    app_module.jobs[job_id] = {"status": status, "logs": [], "result": None}


def test_deletes_clips_source_and_record(dirs):
    out, up = dirs
    _make_job(out, up)
    r = _delete("abc123")
    assert r.status_code == 200 and r.json() == {"deleted": "abc123"}
    assert not (out / "abc123").exists()
    assert not list(up.glob("abc123_*"))
    assert "abc123" not in app_module.jobs


def test_running_job_is_refused(dirs):
    out, up = dirs
    _make_job(out, up, status="processing")
    assert _delete("abc123").status_code == 409
    assert (out / "abc123").exists()


def test_unknown_and_state_dirs_are_404(dirs):
    out, _ = dirs
    (out / ".geoip").mkdir()
    assert _delete("nope").status_code == 404
    assert _delete(".geoip").status_code == 404
    assert (out / ".geoip").exists()


def _call(method, path):
    async def _do():
        t = httpx.ASGITransport(app=app_module.app)
        async with httpx.AsyncClient(transport=t, base_url="http://testserver") as c:
            return await c.request(method, path)
    return asyncio.run(_do())


def test_list_local_jobs_returns_jobs_with_sizes(dirs):
    import json
    out, up = dirs
    _make_job(out, up, job_id="job1", status="completed")
    (out / "job1" / "My_Stream_metadata.json").write_text(
        json.dumps({"shorts": [{"title": "Clip 1"}, {"title": "Clip 2"}]})
    )
    r = _call("GET", "/api/local-jobs")
    assert r.status_code == 200
    items = r.json()["jobs"]
    assert len(items) == 1
    assert items[0]["job_id"] == "job1"
    assert items[0]["clip_count"] == 2
    assert items[0]["title"] == "My_Stream"
    assert items[0]["size_mb"] >= 0


def test_delete_all_jobs_skips_running_jobs(dirs):
    out, up = dirs
    _make_job(out, up, job_id="done1", status="completed")
    _make_job(out, up, job_id="busy1", status="processing")
    r = _call("DELETE", "/api/jobs")
    assert r.status_code == 200
    assert r.json()["deleted_count"] == 1
    assert not (out / "done1").exists()
    assert (out / "busy1").exists()

