import os
import pytest
from subtitles import AUTO_CAPTION_STYLE, CAPTION_PRESETS, generate_ass
import app


def test_auto_caption_style_is_karaoke():
    """Default style must be karaoke so clips get animated/highlighted captions."""
    assert AUTO_CAPTION_STYLE["style"] == "karaoke"
    assert CAPTION_PRESETS["default"]["style"] == "karaoke"


def test_subtitle_request_defaults_to_karaoke():
    """SubtitleRequest model should default to karaoke style."""
    req = app.SubtitleRequest(job_id="job1", clip_index=0)
    assert req.style == "karaoke"


def test_burn_caption_style_uses_ass_for_default_and_edited_words(tmp_path, monkeypatch):
    """Applying default style or edited captions must generate an ASS file with highlights."""
    video = tmp_path / "test.mp4"
    video.write_bytes(b"dummy")
    out = tmp_path / "out.mp4"
    sub = tmp_path / "subs.ass"

    transcript = {
        "segments": [
            {
                "start": 0.0,
                "end": 2.0,
                "text": "hello world",
                "words": [
                    {"word": " hello", "start": 0.0, "end": 1.0},
                    {"word": " world", "start": 1.0, "end": 2.0},
                ],
            }
        ]
    }

    burned_calls = []

    def mock_burn(v_path, s_path, o_path, **kwargs):
        burned_calls.append((v_path, s_path, o_path, kwargs))

    monkeypatch.setattr(app, "burn_subtitles", mock_burn)

    # Test with default style
    ok = app._burn_caption_style(
        str(video), str(out), str(sub), transcript, 0.0, 2.0, AUTO_CAPTION_STYLE
    )
    assert ok is True
    assert len(burned_calls) == 1
    burned_sub = burned_calls[0][1]
    assert burned_sub.endswith(".ass"), f"Expected .ass but got {burned_sub}"
    assert os.path.exists(burned_sub)
    ass_content = open(burned_sub, encoding="utf-8-sig").read()
    assert "[Script Info]" in ass_content
    assert "Dialogue:" in ass_content
    # Active word styling must be present
    assert "\\c" in ass_content or "\\fscx" in ass_content


def test_burn_caption_style_switches_extension_when_sub_path_was_srt(tmp_path, monkeypatch):
    """If caller passes a .srt path but style has karaoke/effect, it must write and burn .ass."""
    video = tmp_path / "test.mp4"
    video.write_bytes(b"dummy")
    out = tmp_path / "out.mp4"
    sub = tmp_path / "subs.srt"

    transcript = {
        "segments": [
            {
                "start": 0.0,
                "end": 1.0,
                "words": [{"word": " test", "start": 0.0, "end": 1.0}],
            }
        ]
    }

    burned_calls = []
    monkeypatch.setattr(app, "burn_subtitles", lambda v, s, o, **kw: burned_calls.append(s))

    ok = app._burn_caption_style(
        str(video), str(out), str(sub), transcript, 0.0, 1.0, {"effect": "pop", "style": "classic"}
    )
    assert ok is True
    assert len(burned_calls) == 1
    assert burned_calls[0].endswith(".ass")
    assert os.path.exists(burned_calls[0])
