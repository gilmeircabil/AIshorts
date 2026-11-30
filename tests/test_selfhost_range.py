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
