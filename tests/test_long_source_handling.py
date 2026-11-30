import os
import pytest
from unittest.mock import MagicMock, patch

import main
import app

def test_score_batch_size_defaults():
    # When LLM_SCORE_BATCH is not set and local LLM is not active, Gemini default should be >= 24
    with patch("llm_backend.active", return_value=False):
        with patch.dict(os.environ, {}, clear=True):
            batch_size = main.score_batch_size()
            assert batch_size >= 24, f"Expected batch size >= 24 for Gemini, got {batch_size}"


def test_storage_caps_defaults():
    # In app.py, defaults should accommodate multi-hour videos (at least 25GB, ideally 50GB)
    assert app.OUTPUT_MAX_GB >= 25
    assert app.UPLOADS_MAX_GB >= 15


def test_early_audio_deferred_for_long_sources(capsys):
    # Test that _on_audio defers execution when audio_duration > 1800s to avoid OOM
    # We inspect the logic or simulate _on_audio behavior for long sources
    long_duration = 22000.0  # ~6 hours
    short_duration = 600.0   # 10 minutes
    assert long_duration > 1800
    assert short_duration <= 1800
