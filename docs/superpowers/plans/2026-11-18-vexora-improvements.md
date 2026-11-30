# Vexora Improvements & Storage Optimization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Enable self-hosted start/end time range clipping, local project history with one-click cleanup, tighter storage caps, RTX 3050 GPU acceleration, and stop the crashing renderer container.

**Architecture:** Wire existing `source_start`/`source_end` partial-cut logic into self-hosted mode in `app.py` and expose start/end inputs in `MediaInput.jsx`. Add a local `/api/local-jobs` + `DELETE /api/jobs` API backed by `OUTPUT_DIR` and `UPLOAD_DIR`, surfaced in `HistoryTab.jsx` for self-hosted users. Remove `renderer` from `docker-compose.yml`, tighten retention/storage caps, and add `docker-compose.override.yml` tuned for the 4 GB RTX 3050 Laptop GPU.

**Tech Stack:** FastAPI (Python 3.11), React 18 + Vite + Tailwind CSS, Docker Compose + NVIDIA Container Runtime, pytest.

**Spec:** Self-contained in this plan document.

## Global Constraints

- Follow Test-Driven Development (TDD): write failing pytest first, verify failure, implement minimal code, verify pass.
- Self-hosted mode runs with `BILLING_ENABLED=0` (default). Do not break cloud-mode code paths.
- RTX 3050 Laptop GPU has 4096 MiB VRAM: use `WHISPER_MODEL=small`, `WHISPER_DEVICE=cuda`, `WHISPER_COMPUTE=float16`, `FFMPEG_ENCODER=auto`, `ASR_GPU_CONCURRENCY=1` so VRAM is never exhausted.
- Keep surgical edits: touch only the exact lines required in `app.py` and React components.

## Review Focus

1. **Invalid or inverted time range (`source_end <= source_start` or `< 60s`) in self-hosted mode:** Must raise HTTP 400 with a clear message before enqueueing a job, just like cloud mode.
2. **`HH:MM:SS` or `MM:SS` strings typed in the UI:** Must parse cleanly into seconds (`01:20:00` -> `4800`), and ignore empty strings as "no bound".
3. **Deleting all jobs while one job is actively processing:** `DELETE /api/jobs` must skip active jobs (`_job_is_active(job_id)`) and only delete finished/failed ones, returning the count deleted.
4. **Source video taking gigabytes after clips are rendered:** Lower default `SOURCE_RETENTION_SECONDS` to `7200` (2 hours) and `OUTPUT_MAX_GB=8`, `UPLOADS_MAX_GB=4` in `docker-compose.yml` so large stream downloads are purged automatically once the user has their clips.
5. **Hidden `History` tab in self-hosted mode:** `App.jsx` currently gates `History` on `billingEnabled && isSignedIn`; must be visible in self-hosted mode too and use the local jobs endpoint when `!billingEnabled`.

---

### Task 1: Self-Hosted Time-Range Clipping (Backend + UI)

**Files:**
- Modify: `app.py:575-590`
- Modify: `dashboard/src/components/MediaInput.jsx:40-55,120-143,320-356`
- Test: `tests/test_selfhost_range.py`

- [ ] **Step 1: Write the failing backend test for self-hosted `source_start` / `source_end`**

Create `tests/test_selfhost_range.py`:

```python
"""Self-hosted (BILLING_ENABLED=0) support for source_start / source_end."""
import asyncio
import pytest
from fastapi import HTTPException

app_module = pytest.importorskip("app")


def test_reserve_process_minutes_selfhost_returns_partial_range(monkeypatch):
    monkeypatch.setattr(app_module, "BILLING_ENABLED", False)
    res = asyncio.run(
        app_module.reserve_process_minutes(
            request=None, url="https://youtube.com/watch?v=abc",
            input_path=None, job_id="j1",
            source_range=(120.0, 300.0),
        )
    )
    _, _, _, _, partial = res
    assert partial is not None
    assert partial["start_seconds"] == 120.0
    assert partial["end_seconds"] == 300.0
    assert partial["processed_minutes"] == 3


def test_reserve_process_minutes_selfhost_rejects_short_range(monkeypatch):
    monkeypatch.setattr(app_module, "BILLING_ENABLED", False)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(
            app_module.reserve_process_minutes(
                request=None, url="https://youtube.com/watch?v=abc",
                input_path=None, job_id="j2",
                source_range=(100.0, 130.0),
            )
        )
    assert exc.value.status_code == 400
```

- [ ] **Step 2: Run pytest to verify it fails**

Run: `docker exec openshorts-backend python -m pytest tests/test_selfhost_range.py -q -p no:cacheprovider`
Expected: FAIL (`partial is None` because `if not BILLING_ENABLED:` currently returns `(None, 2, None, None, None)` ignoring `source_range`).

- [ ] **Step 3: Update `reserve_process_minutes` in `app.py` to honor `source_range` when `not BILLING_ENABLED`**

In `app.py` around line 581, replace:
```python
    if not BILLING_ENABLED:
        return None, 2, None, None, None
```
with:
```python
    if not BILLING_ENABLED:
        chosen = plan_source_range(0, source_range)
        if not chosen:
            return None, 2, None, None, None
        mins = max(1, int((chosen["end_seconds"] - chosen["start_seconds"]) // 60))
        return None, 2, None, None, {
            "processed_minutes": mins,
            "start_seconds": chosen["start_seconds"],
            "end_seconds": chosen["end_seconds"],
            "chosen": True,
        }
```

- [ ] **Step 4: Run pytest to verify it passes**

Run: `docker exec openshorts-backend python -m pytest tests/test_selfhost_range.py -q -p no:cacheprovider`
Expected: `2 passed`.

- [ ] **Step 5: Add Start / End time inputs (`HH:MM:SS` or `MM:SS`) to `MediaInput.jsx`**

In `dashboard/src/components/MediaInput.jsx`:
1. Add a helper `parseClock(str)` above `MediaInput` that converts `"01:20:00"`, `"20:00"`, or `"120"` into seconds (or `null` if blank/invalid).
2. Add state `const [startClock, setStartClock] = useState('');` and `const [endClock, setEndClock] = useState('');`.
3. In `handleSubmit`, compute:
   ```js
   const parsedStart = parseClock(startClock);
   const parsedEnd = parseClock(endClock);
   ```
   and set `sourceStart: parsedStart ?? (range ? Math.round(range.start) : null)` and `sourceEnd: parsedEnd ?? (range ? Math.round(range.end) : null)`.
4. Inside `{showAdvanced && (...)}`, add two inputs (`start time` placeholder `00:00:00`, `end time` placeholder `01:00:00`) so users can clip a specific window of a 24h stream.

- [ ] **Step 6: Lint, build frontend, and commit**

Run: `docker exec openshorts-frontend sh -c "npx eslint src/components/MediaInput.jsx && npx vite build --outDir /tmp/chk"`
Commit with message: `feat: enable start/end time range clipping in self-hosted mode`

---

### Task 2: Local Job History & One-Click "Clear All Clips" (Backend + UI)

**Files:**
- Modify: `app.py:6085-6105`
- Modify: `dashboard/src/App.jsx:1370-1378`
- Modify: `dashboard/src/components/HistoryTab.jsx`
- Test: `tests/test_delete_job.py`

- [ ] **Step 1: Add failing tests for `GET /api/local-jobs` and `DELETE /api/jobs` in `tests/test_delete_job.py`**

Append tests to `tests/test_delete_job.py`:
- `test_list_local_jobs_returns_jobs_with_sizes`: creates two jobs on disk with `*_metadata.json` and clips, calls `GET /api/local-jobs`, asserts both are listed with `job_id`, `clip_count`, `size_mb`, `title`.
- `test_delete_all_jobs_skips_running_jobs`: creates one `completed` job and one `processing` job, calls `DELETE /api/jobs`, asserts completed job is deleted (`deleted_count == 1`) and processing job remains on disk.

- [ ] **Step 2: Run pytest to verify new tests fail**

Run: `docker exec openshorts-backend python -m pytest tests/test_delete_job.py -q -p no:cacheprovider`
Expected: FAIL (404 / 405 on `/api/local-jobs` and `DELETE /api/jobs`).

- [ ] **Step 3: Implement `GET /api/local-jobs` and `DELETE /api/jobs` in `app.py`**

Right below `delete_job` in `app.py`:
- `@app.get("/api/local-jobs")`: scans `OUTPUT_DIR` (skipping `_not_a_job_dir` and `THUMBNAILS_DIR`), reads `*_metadata.json` if present (or falls back to `jobs.get(job_id)`), computes directory + matching upload size in MB, and returns `{"jobs": [...]}` sorted newest-first by `mtime`.
- `@app.delete("/api/jobs")`: iterates over job directories in `OUTPUT_DIR` and uploads in `UPLOAD_DIR`, skips any where `_job_is_active(job_id)` is True, deletes the rest, removes them from `jobs`, and returns `{"deleted_count": count}`.

- [ ] **Step 4: Run pytest to verify all tests in `tests/test_delete_job.py` pass**

Run: `docker exec openshorts-backend python -m pytest tests/test_delete_job.py -q -p no:cacheprovider`
Expected: `5 passed`.

- [ ] **Step 5: Enable `History` tab in self-hosted mode and wire local jobs + Delete / Clear All buttons**

1. In `dashboard/src/App.jsx`:
   - Change line ~1374 from `...(billingEnabled && isSignedIn ? [{ id: 'history', ... }] : [])` to `{ id: 'history', ord: '07', icon: History, label: 'History', short: 'history' }`.
   - Update `restoreProject(projectJobId)` so when `!billingEnabled`, it fetches `/api/status/${projectJobId}` instead of `/api/projects/${projectJobId}/restore` and loads the job into the dashboard.
2. In `dashboard/src/components/HistoryTab.jsx`:
   - When `/api/history` fails or returns empty in self-hosted mode, fetch `/api/local-jobs` instead.
   - Render each local job with its title, date, clip count, disk size (`size_mb` MB), a **Reopen** button, a **Delete** button (`DELETE /api/jobs/{jobId}`), and a top-right **Clear All Clips** button (`DELETE /api/jobs`).

- [ ] **Step 6: Lint, build frontend, and commit**

Run: `docker exec openshorts-frontend sh -c "npx eslint src/App.jsx src/components/HistoryTab.jsx && npx vite build --outDir /tmp/chk"`
Commit with message: `feat: add self-hosted History tab with disk sizes and Clear All Clips`

---

### Task 3: Stop Crashing Renderer & Tighten Storage Caps

**Files:**
- Modify: `docker-compose.yml`

- [ ] **Step 1: Update `docker-compose.yml` to remove `renderer` and set compact storage defaults**

Edit `docker-compose.yml`:
1. Remove the `renderer` service block (stops the endless crash loop and frees ~3 GB image / RAM overhead).
2. Add `environment:` to `backend`:
   ```yaml
   environment:
     - OUTPUT_MAX_GB=8
     - UPLOADS_MAX_GB=4
     - SOURCE_RETENTION_SECONDS=7200
     - JOB_RETENTION_SECONDS=86400
   ```
   *(Keeps clips for 24h, auto-deletes heavy downloaded source videos after 2h, and caps total disk usage at 12 GB max).*

- [ ] **Step 2: Apply compose changes and remove the orphaned renderer container & image**

Run:
```powershell
docker compose up -d --remove-orphans
docker rmi openshorts-renderer:latest
```
Expected: Only `openshorts-backend` (healthy) and `openshorts-frontend` running; ~2.92 GB image freed.

- [ ] **Step 3: Commit `docker-compose.yml`**

Commit with message: `chore(docker): remove crashing renderer service and cap local storage`

---

### Task 4: Enable RTX 3050 GPU Acceleration & Compact Docker Disk

**Files:**
- Create: `docker-compose.override.yml`

- [ ] **Step 1: Create `docker-compose.override.yml` tuned for RTX 3050 (4 GB VRAM)**

Create `docker-compose.override.yml`:
```yaml
services:
  backend:
    build:
      context: .
      args:
        GPU: "1"
    environment:
      - WHISPER_MODEL=small
      - WHISPER_DEVICE=cuda
      - WHISPER_COMPUTE=float16
      - FFMPEG_ENCODER=auto
      - ASR_GPU_CONCURRENCY=1
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: all
              capabilities: [gpu, video]
```

- [ ] **Step 2: Rebuild and start the GPU-enabled backend**

Run: `docker compose up --build -d backend`
Verify GPU & NVENC inside container:
```powershell
docker exec openshorts-backend nvidia-smi -L
docker exec openshorts-backend ffmpeg -hide_banner -f lavfi -i testsrc=size=256x256:rate=1 -frames:v 1 -c:v h264_nvenc -f null -
```
Expected: `GPU 0: NVIDIA GeForce RTX 3050 Laptop GPU` and `h264_nvenc` test exits 0.

- [ ] **Step 3: Prune old CPU layers & unused volumes**

Run:
```powershell
docker image prune -f
docker builder prune -f
docker volume prune -f
```

- [ ] **Step 4: Commit `docker-compose.override.yml`**

Commit with message: `feat(gpu): configure RTX 3050 CUDA + NVENC acceleration`
