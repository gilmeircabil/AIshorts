"""Viral 9:16 Ranking Video Maker: AI auto-ranking, Pillow overlay graphics, and timed SFX mixing."""
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
from ffmpeg_utils import video_encode_args, QUALITY, METADATA_SCRUB
from ranking_sfx import BUILTIN_SFX, list_available_sfx, resolve_sfx_path

OUT_W, OUT_H = 1080, 1920
BANNER_H = 346
VIDEO_H = OUT_H - BANNER_H
RANK_COLORS = {
    1: (255, 215, 0, 255),    # Gold
    2: (255, 140, 0, 255),    # Orange
    3: (255, 59, 48, 255),    # Red
    4: (255, 255, 255, 255),  # White
    5: (255, 255, 255, 255),  # White
}
DEFAULT_SFX_CYCLE = ["dramatic_hit", "vine_boom", "record_scratch", "bonk", "vine_boom"]

_FONT_CANDIDATES = [
    os.path.join(os.path.dirname(__file__), "fonts", "Montserrat-ExtraBold.ttf"),
    "/usr/local/share/fonts/openshorts/Montserrat-ExtraBold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
_EMOJI_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
]


def _load_font(size):
    for p in _FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _load_emoji_font():
    for p in _EMOJI_FONT_CANDIDATES:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, 109)
            except Exception:
                return None
    return None


def _is_emoji_char(ch):
    cp = ord(ch)
    return cp >= 0x1F000 or (0x2600 <= cp <= 0x27BF) or cp in (0xFE0F, 0x200D)


def _split_text_and_emojis(text):
    """Split text into [(is_emoji, chunk)] preserving multi-codepoint emoji clusters."""
    parts, buf, buf_emoji = [], "", None
    for ch in text:
        em = _is_emoji_char(ch)
        if buf_emoji is None or em == buf_emoji:
            buf += ch
            buf_emoji = em
        else:
            parts.append((buf_emoji, buf))
            buf, buf_emoji = ch, em
    if buf:
        parts.append((buf_emoji, buf))
    return parts


def _draw_text_with_emoji(img, draw, xy, text, font, fill, stroke_w=6, emoji_font=None):
    """Draw bold outlined text with full-color NotoColorEmoji fallback."""
    x, y = xy
    target_h = int(font.size * 1.05) if hasattr(font, "size") else 48
    for is_em, chunk in _split_text_and_emojis(text):
        if is_em and emoji_font is not None:
            try:
                tile = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
                td = ImageDraw.Draw(tile)
                td.text((10, 10), chunk, font=emoji_font, embedded_color=True)
                bbox = tile.getbbox()
                if bbox:
                    cropped = tile.crop(bbox)
                    scale = target_h / max(1, cropped.height)
                    nw, nh = max(1, int(cropped.width * scale)), max(1, int(cropped.height * scale))
                    resized = cropped.resize((nw, nh), Image.LANCZOS)
                    img.alpha_composite(resized, (int(x), int(y + 4)))
                    x += nw + 6
                    continue
            except Exception:
                pass
        if not is_em:
            draw.text((x, y), chunk, font=font, fill=fill, stroke_width=stroke_w, stroke_fill=(0, 0, 0, 255))
            bbox = draw.textbbox((x, y), chunk, font=font, stroke_width=stroke_w)
            x = bbox[2]
    return x


def _draw_centered_segments(draw, y, segments, max_w=980, base_size=68):
    """Draw a centered multi-colored line of text, auto-shrinking font size to fit max_w."""
    size = base_size
    while size >= 36:
        font = _load_font(size)
        total_w = sum(draw.textlength(txt, font=font) for txt, _ in segments)
        if total_w <= max_w:
            break
        size -= 4
    x = (OUT_W - total_w) / 2.0
    for txt, color in segments:
        if not txt:
            continue
        draw.text((x, y), txt, font=font, fill=color)
        x += draw.textlength(txt, font=font)


def render_overlay_png(out_path, title, items, watermark="", bait_numbering=False, active_rank=None):
    """Render 1080x1920 RGBA overlay PNG with top black banner, colored title, and ranking list."""
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    img = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Top opaque black header banner
    draw.rectangle([0, 0, OUT_W, BANNER_H], fill=(0, 0, 0, 255))

    # Centered 2-line title with colored accent words
    l1_pre = title.get("line1_prefix", "Ranking ")
    l1_acc = title.get("line1_accent", "Funniest")
    l1_color = title.get("line1_accent_color", "#FF2E2E")
    l2_acc = title.get("line2_accent", "Moments")
    l2_color = title.get("line2_accent_color", "#38E8FF")
    l2_suf = title.get("line2_suffix", "")

    _draw_centered_segments(draw, 118, [(l1_pre, "#FFFFFF"), (l1_acc, l1_color)])
    _draw_centered_segments(draw, 206, [(l2_acc, l2_color), (l2_suf, "#FFFFFF")])

    # Left persistent ranking rows (rows 1..N evenly spaced between y=740..1420)
    sorted_items = sorted(items, key=lambda it: it["rank"])
    n = max(1, len(sorted_items))
    num_font = _load_font(56)
    lbl_font = _load_font(44)
    active_lbl_font = _load_font(50)
    emoji_font = _load_emoji_font()
    y_start, y_step = 740, int(680 / max(4, n - 1))

    for idx, item in enumerate(sorted_items):
        rank = item["rank"]
        is_active = (active_rank is not None and rank == active_rank)
        disp_num = rank
        if bait_numbering and n == 5:
            disp_num = {4: 6, 5: 4}.get(rank, rank)
        y = y_start + idx * y_step
        color = RANK_COLORS.get(rank, (255, 255, 255, 255))
        num_str = f"{disp_num}."
        # Crisp drop shadow + thick outline for readability over bright water/sky
        draw.text((58, y + 4), num_str, font=num_font, fill=(0, 0, 0, 180))
        draw.text((54, y), num_str, font=num_font, fill=color, stroke_width=7, stroke_fill=(0, 0, 0, 255))
        if item.get("revealed") and item.get("label"):
            nb = draw.textbbox((54, y), num_str, font=num_font, stroke_width=7)
            use_font = active_lbl_font if is_active else lbl_font
            lbl_fill = (255, 255, 255, 255) if is_active else (240, 240, 240, 235)
            _draw_text_with_emoji(
                img, draw, (nb[2] + 14, y + (3 if is_active else 6)), item["label"],
                use_font, lbl_fill, stroke_w=7 if is_active else 6, emoji_font=emoji_font,
            )

    if watermark and watermark.strip():
        wm_font = _load_font(30)
        wm = watermark.strip()
        wm_w = draw.textlength(wm, font=wm_font)
        draw.text(((OUT_W - wm_w) / 2.0, 1650), wm, font=wm_font, fill=(255, 255, 255, 215),
                  stroke_width=3, stroke_fill=(0, 0, 0, 200))

    img.save(out_path, "PNG")
    return out_path


def get_clip_duration(path):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", path],
            stderr=subprocess.DEVNULL, timeout=15,
        ).decode().strip()
        return max(0.2, float(out))
    except Exception:
        return 3.0


def _has_audio(path):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "a:0",
             "-show_entries", "stream=codec_type", "-of", "csv=p=0", path],
            stderr=subprocess.DEVNULL, timeout=15,
        ).decode().strip()
        return bool(out)
    except Exception:
        return False


def _extract_keyframes_bytes(path, fracs=(0.15, 0.45, 0.70, 0.90), max_w=360):
    """Extract timestamped JPEG keyframes in a single fast VideoCapture pass (no ffmpeg spawn loop)."""
    import cv2
    dur = get_clip_duration(path)
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        return []
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    out = []
    for frac in fracs:
        ts = dur * frac
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(ts * fps))
        ok, frame = cap.read()
        if ok and frame is not None:
            h, w = frame.shape[:2]
            if w > max_w:
                frame = cv2.resize(frame, (max_w, max(2, int(h * max_w / w))), interpolation=cv2.INTER_AREA)
            ok_enc, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 72])
            if ok_enc:
                out.append((ts, buf.tobytes()))
    cap.release()
    return out


def detect_scene_segments(video_path, min_len=1.3, max_len=16.0, threshold=27.0):
    """Frame-accurate shot boundary detection using PySceneDetect (with FFmpeg fallback).
    Applies a small 0.08s inset at cut boundaries so zero bleed frames from adjacent clips appear.
    """
    total_dur = get_clip_duration(video_path)
    if total_dur <= min_len:
        return [(0.0, round(total_dur, 2))]

    raw_pairs = []
    try:
        from scenedetect import detect, ContentDetector
        scenes = detect(video_path, ContentDetector(threshold=float(threshold), min_scene_len=15))
        for s_tc, e_tc in scenes:
            raw_pairs.append((float(s_tc.seconds), float(e_tc.seconds)))
    except Exception as e:
        print(f"⚠️ [ranking_video] PySceneDetect fallback to FFmpeg: {e}")

    if not raw_pairs:
        cmd = [
            "ffmpeg", "-i", video_path,
            "-vf", "fps=4,scale=160:-2,select='gt(scene,0.28)',showinfo",
            "-f", "null", "-",
        ]
        cuts = [0.0]
        try:
            res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=60)
            for m in re.finditer(r"pts_time:([0-9]+(?:\.[0-9]+)?)", res.stderr.decode(errors="ignore")):
                t = float(m.group(1))
                if t - cuts[-1] >= min_len and total_dur - t >= 1.0:
                    cuts.append(round(t, 2))
        except Exception:
            pass
        cuts.append(round(total_dur, 2))
        raw_pairs = [(cuts[i], cuts[i + 1]) for i in range(len(cuts) - 1)]

    # Inset boundaries slightly (0.08s) to prevent any 1-2 frame bleed from adjacent clips
    segments = []
    for s, e in raw_pairs:
        s_in = round(s + 0.08, 2) if s > 0.1 else round(s, 2)
        e_in = round(e - 0.08, 2) if e < total_dur - 0.1 else round(e, 2)
        if e_in - s_in < min_len:
            continue
        if e_in - s_in > max_len + 2.0:
            chunks = max(2, int(round((e_in - s_in) / 10.0)))
            step = (e_in - s_in) / chunks
            for k in range(chunks):
                segments.append((round(s_in + k * step, 2), round(s_in + (k + 1) * step, 2)))
        else:
            segments.append((s_in, e_in))
    return segments or [(0.0, round(total_dur, 2))]


def _score_scenes_batch(video_path, scenes):
    """Score all scenes using ONE open VideoCapture (10x-30x faster than reopening per scene)."""
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return [(s, e, 0.0) for (s, e) in scenes]
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    results = []
    for s, e in scenes:
        dur = max(0.5, e - s)
        grays = []
        for frac in (0.2, 0.5, 0.8):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int((s + dur * frac) * fps))
            ok, frame = cap.read()
            if ok and frame is not None:
                small = cv2.resize(frame, (120, 90), interpolation=cv2.INTER_AREA)
                grays.append(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32))
        if len(grays) < 2:
            results.append((s, e, 0.0))
            continue
        brightness = float(np.mean([g.mean() for g in grays]))
        contrast = float(np.mean([g.std() for g in grays]))
        if brightness < 18.0 or contrast < 12.0:
            results.append((s, e, 0.0))
            continue
        motion = float(np.mean([np.abs(grays[i + 1] - grays[i]).mean() for i in range(len(grays) - 1)]))
        results.append((s, e, round(motion * 2.0 + min(contrast, 60.0) * 0.25, 2)))
    cap.release()
    return results


def _score_scene_activity(video_path, start_sec, end_sec):
    """Score a single scene by visual motion + non-black richness."""
    return _score_scenes_batch(video_path, [(start_sec, end_sec)])[0][2]


def _call_gemini_json(client, parts):
    """Try available Gemini vision models with 503 retry and return raw JSON text."""
    import time
    from google.genai import types
    candidates = []
    env_m = os.environ.get("GEMINI_MODEL", "").strip()
    if env_m:
        candidates.append(env_m)
    for m in ("gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"):
        if m not in candidates:
            candidates.append(m)
    last_err = None
    for attempt in range(2):
        for model_name in candidates:
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=parts,
                    config=types.GenerateContentConfig(response_mime_type="application/json"),
                )
                if resp and resp.text:
                    return resp.text
            except Exception as e:
                last_err = e
                print(f"⚠️ [ranking_video] Model {model_name} failed: {e}")
        if attempt == 0 and last_err and ("503" in str(last_err) or "UNAVAILABLE" in str(last_err)):
            time.sleep(2.5)
        else:
            break
    raise last_err or RuntimeError("No Gemini vision model succeeded")


def _smart_fallback_title(source_title=""):
    """Build a specific 2-line ranking title from a video/file title when Gemini is unavailable."""
    clean = re.sub(r"[^\w\s&'-]", " ", str(source_title or "")).strip()
    clean = re.sub(r"\b(part|ep|episode|vol|compilation|video|videos|shorts|clip|clips|mp4|mov)\b", "", clean, flags=re.I)
    words = [w for w in clean.split() if len(w) >= 2 and not w.isdigit()]
    if len(words) >= 2:
        l2_acc = words[0].capitalize()
        l2_suf = " " + " ".join(w.capitalize() for w in words[1:3])
    elif len(words) == 1:
        l2_acc, l2_suf = words[0].capitalize(), " Moments"
    else:
        l2_acc, l2_suf = "Wildest", " Moments"
    return {
        "line1_prefix": "Ranking ", "line1_accent": "Funniest",
        "line1_accent_color": "#FF2E2E", "line2_accent": l2_acc,
        "line2_accent_color": "#38E8FF", "line2_suffix": l2_suf,
    }


FALLBACK_LABELS = ["Wait for it 💀", "No way 😱", "Instant regret 😳", "Too funny 🤣", "Pure chaos 🔥"]


def _default_sfx_pool():
    """Return real SFX ids from user's folder if present, else built-in cycle."""
    avail = [s["id"] for s in list_available_sfx() if s["id"] != "none"]
    if not avail:
        return list(DEFAULT_SFX_CYCLE)
    # Pick well-spaced variety across the user's SFX folder
    step = max(1, len(avail) // 5)
    return [avail[(i * step) % len(avail)] for i in range(5)]


def analyze_and_rank_clips(clip_paths, api_key=None, work_dir="/tmp/ranking_ai", source_title=""):
    """Use Gemini Vision to rank clips 1..N, write title/labels, and pick SFX + impact timing."""
    n = len(clip_paths)
    durations = [round(get_clip_duration(p), 2) for p in clip_paths]
    default_pool = _default_sfx_pool()
    sfx_ids = [s["id"] for s in list_available_sfx()]
    fallback = {
        "title": _smart_fallback_title(source_title),
        "ai_warning": "",
        "clips": [
            {
                "clip_index": i,
                "rank": i + 1,
                "label": FALLBACK_LABELS[i % len(FALLBACK_LABELS)],
                "sfx_id": default_pool[i % len(default_pool)],
                "impact_sec": round(min(durations[i], 15.0) * 0.65, 2),
                "start_sec": 0.0,
                "end_sec": round(min(durations[i], 15.0), 2) if durations[i] > 20.0 else durations[i],
                "duration": durations[i],
                "reason": "Auto-ordered clip",
            }
            for i in range(n)
        ],
    }

    key = (api_key or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not key or n == 0:
        if not key:
            fallback["ai_warning"] = "No Gemini API key set — using smart fallback labels. Add your key in Settings for AI titles."
        return fallback

    try:
        from google import genai
        from google.genai import types

        os.makedirs(work_dir, exist_ok=True)
        parts = [
            f"You are a top viral YouTube Shorts & TikTok ranking editor. I am giving you {n} video clips "
            f"(4 timestamped keyframes each, indexed 0 to {n - 1}, with durations {durations} seconds).\n"
            f"Analyze what ACTUALLY happens visually in every clip:\n"
            f"1. Rank them from 1 (BEST / FUNNIEST / MOST SHOCKING climax, shown last) to {n} (opener, shown first).\n"
            f"2. Write a SPECIFIC, catchy 2-line ranking title naming the exact theme/subject you see in the clips "
            f"(e.g. 'Ranking ' + 'Funniest' / 'Dog' + ' Moments'). NEVER use generic 'Viral Moments'.\n"
            f"3. For each clip, write a short, punchy 1-3 word reaction label describing THAT clip's exact action "
            f"+ 1 fitting emoji (e.g. 'Look out 💀', 'Bad timing 🤣', 'Snapped 😱'). NEVER write 'Clip #1'.\n"
            f"4. Trim out any awkward dead lead-in or boring trailing seconds: set start_sec and end_sec to keep "
            f"ONLY the best complete funny part (natural length 3s–15s, e.g. 5s for a quick gag or 8s for a longer setup — "
            f"never cut off the punchline/reaction!).\n"
            f"5. Pick the EXACT best-fitting sound effect filename from {sfx_ids} and impact_sec (seconds AFTER start_sec).\n"
            f"Return STRICT JSON only:\n"
            '{"title":{"line1_prefix":"Ranking ","line1_accent":"...","line2_accent":"...","line2_suffix":" ..."},'
            f'"clips":[{{"clip_index":0,"rank":1,"label":"Bad timing 🤣","start_sec":0.0,"end_sec":6.5,"sfx_id":"{default_pool[0]}","impact_sec":3.2,"reason":"..."}}]}}'
        ]
        for idx, p in enumerate(clip_paths):
            parts.append(f"--- Clip {idx} (duration {durations[idx]}s) ---")
            for ts, jpg_bytes in _extract_keyframes_bytes(p):
                parts.append(f"[t={ts:.1f}s]")
                parts.append(types.Part.from_bytes(data=jpg_bytes, mime_type="image/jpeg"))

        client = genai.Client(api_key=key)
        raw_text = _call_gemini_json(client, parts)
        raw = re.sub(r"^```(?:json)?|```$", "", (raw_text or "").strip()).strip()
        data = json.loads(raw)

        # Validate & normalize ranks 1..n
        seen_idx, parsed_clips = set(), []
        for item in data.get("clips", []):
            ci = int(item.get("clip_index", -1))
            if 0 <= ci < n and ci not in seen_idx:
                seen_idx.add(ci)
                sfx = item.get("sfx_id", default_pool[0])
                if sfx not in sfx_ids:
                    sfx = default_pool[0]
                s_val = max(0.0, min(durations[ci] - 1.5, float(item.get("start_sec", 0.0) or 0.0)))
                default_e = round(min(durations[ci], 15.0), 2) if durations[ci] > 20.0 else durations[ci]
                e_val = float(item.get("end_sec", default_e) or default_e)
                e_val = max(s_val + 2.0, min(durations[ci], e_val))
                seg_d = max(1.0, e_val - s_val)
                imp = max(0.1, min(seg_d - 0.1, float(item.get("impact_sec", seg_d * 0.65))))
                parsed_clips.append({
                    "clip_index": ci,
                    "rank": int(item.get("rank", len(parsed_clips) + 1)),
                    "label": str(item.get("label", f"Clip #{ci + 1}"))[:26],
                    "sfx_id": sfx,
                    "impact_sec": round(imp, 2),
                    "start_sec": round(s_val, 2),
                    "end_sec": round(e_val, 2),
                    "duration": durations[ci],
                    "reason": str(item.get("reason", ""))[:120],
                })
        for ci in range(n):
            if ci not in seen_idx:
                parsed_clips.append(fallback["clips"][ci])
        parsed_clips.sort(key=lambda c: c["rank"])
        for new_rank, c in enumerate(parsed_clips, 1):
            c["rank"] = new_rank

        t = data.get("title") or {}
        return {
            "title": {
                "line1_prefix": str(t.get("line1_prefix", "Ranking ")),
                "line1_accent": str(t.get("line1_accent", "Funniest")),
                "line1_accent_color": "#FF2E2E",
                "line2_accent": str(t.get("line2_accent", "Viral")),
                "line2_accent_color": "#38E8FF",
                "line2_suffix": str(t.get("line2_suffix", " Moments")),
            },
            "clips": parsed_clips,
        }
    except Exception as e:
        print(f"⚠️ [ranking_video] AI ranking fallback: {e}")
        msg = "Gemini API free-tier quota exceeded (429)" if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e) else "Gemini API temporarily overloaded (503)"
        fallback["ai_warning"] = f"{msg} — used fallback title & labels. You can edit them below or retry in a minute."
        return fallback


def _cut_subclip(src_path, out_path, start_sec, end_sec):
    """Fast frame-accurate subclip cut for moment extraction."""
    dur = max(1.0, float(end_sec) - float(start_sec))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-ss", f"{max(0.0, float(start_sec)):.2f}", "-i", src_path,
        "-t", f"{dur:.2f}",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out_path,
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
    return res.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 0


def extract_top_moments_from_long_video(video_path, work_dir, count=5, api_key=None,
                                        source_start=None, source_end=None, source_title=""):
    """Detect real scene boundaries in 1 long video (optionally within source_start..source_end), pick top N scenes."""
    os.makedirs(work_dir, exist_ok=True)
    orig_dur = get_clip_duration(video_path)
    if source_start is not None or source_end is not None:
        s_rng = max(0.0, float(source_start or 0.0))
        e_rng = min(orig_dur, float(source_end)) if source_end is not None and float(source_end) > s_rng + 2.0 else orig_dur
        if s_rng > 0.1 or e_rng < orig_dur - 0.5:
            sliced = os.path.join(work_dir, "range_source.mp4")
            if _cut_subclip(video_path, sliced, s_rng, e_rng):
                video_path = sliced
    total_dur = get_clip_duration(video_path)
    count = max(2, min(5, int(count)))
    sfx_ids = [s["id"] for s in list_available_sfx()]
    default_pool = _default_sfx_pool()

    # 1. Detect exact frame-accurate shot boundaries (PySceneDetect) so clips never bleed into each other
    raw_scenes = detect_scene_segments(video_path, min_len=1.3, max_len=15.0)
    if total_dur > 45.0:
        trimmed_scenes = [(s, e) for (s, e) in raw_scenes if s >= 2.5 and e <= total_dur - 5.0]
        if len(trimmed_scenes) >= count:
            raw_scenes = trimmed_scenes
    if len(raw_scenes) < count:
        step = total_dur / count
        raw_scenes = [(round(i * step, 2), round(min(total_dur, (i + 1) * step), 2)) for i in range(count)]

    # Score all scenes in a single VideoCapture pass so awkward/static/black cards are dropped fast
    scored = _score_scenes_batch(video_path, raw_scenes)
    active = [x for x in scored if x[2] > 0.0]
    pool = active if len(active) >= count else scored
    # Keep top 14 highest-action candidate scenes, sorted chronologically
    top_scored = sorted(pool, key=lambda x: x[2], reverse=True)[:14]
    candidates = [(s, e) for (s, e, _) in sorted(top_scored, key=lambda x: x[0])]

    # Default fallback: top `count` highest-action scenes
    top_fb = sorted(pool, key=lambda x: x[2], reverse=True)[:count]
    moments = []
    for i, (s, e, _) in enumerate(top_fb):
        d = round(max(1.5, e - s), 2)
        moments.append({
            "start_sec": s, "end_sec": e, "rank": i + 1,
            "label": FALLBACK_LABELS[i % len(FALLBACK_LABELS)],
            "sfx_id": default_pool[i % len(default_pool)],
            "impact_sec": round(d * 0.65, 2), "reason": "High-action scene clip",
        })
    title = _smart_fallback_title(source_title)
    ai_warning = ""

    key = (api_key or os.environ.get("GEMINI_API_KEY") or "").strip()
    if not key:
        ai_warning = "No Gemini API key set — using smart fallback title & labels."
    if key and total_dur >= 6.0:
        try:
            from google import genai
            from google.genai import types

            frame_dir = os.path.join(work_dir, "scan_frames")
            os.makedirs(frame_dir, exist_ok=True)
            scene_desc = ", ".join(f"#{i}: {s:.1f}s-{e:.1f}s ({e - s:.1f}s)" for i, (s, e) in enumerate(candidates))
            parts = [
                f"You are a top viral YouTube Shorts & TikTok ranking editor. I pre-filtered the {len(candidates)} "
                f"highest-action scenes in one {total_dur:.1f}s video: [{scene_desc}].\n"
                f"For each scene I am giving you 3 timestamped keyframes (start, middle, ending/punchline).\n"
                f"1. Pick ONLY the {count} funniest, cleanest, most satisfying COMPLETE moments by scene_index "
                f"(0..{len(candidates) - 1}). REJECT boring, confusing, static, or awkward clips!\n"
                f"2. Each clip can have its own natural length (e.g. 5s for a quick fail, 8s–12s for a longer joke) — "
                f"you may optionally refine start_sec/end_sec inside the scene to trim dead lead-in, but NEVER cut off the punchline!\n"
                f"3. Rank them 1 (BEST / FUNNIEST climax, shown last) to {count} (opener, shown first).\n"
                f"4. Write a SPECIFIC, catchy 2-line ranking title naming the exact subject you see (NEVER generic 'Viral Moments').\n"
                f"5. Write a punchy 1-3 word reaction label + 1 fitting emoji for each scene (NEVER 'Moment #1').\n"
                f"6. Pick the EXACT best SFX filename from {sfx_ids} and impact_sec (seconds AFTER start_sec where the punchline hits).\n"
                f"Return STRICT JSON only:\n"
                '{"title":{"line1_prefix":"Ranking ","line1_accent":"...","line2_accent":"...","line2_suffix":" ..."},'
                f'"moments":[{{"scene_index":0,"start_sec":12.0,"end_sec":17.5,"rank":1,"label":"Bad timing 🤣","sfx_id":"{default_pool[0]}","impact_sec":3.2,"reason":"..."}}]}}'
            ]
            import cv2
            cap_scan = cv2.VideoCapture(video_path)
            scan_fps = cap_scan.get(cv2.CAP_PROP_FPS) or 30.0
            for i, (s, e) in enumerate(candidates):
                parts.append(f"--- Scene {i} ({s:.1f}s to {e:.1f}s, dur {e - s:.1f}s) ---")
                for frac in (0.20, 0.55, 0.85):
                    ts = s + (e - s) * frac
                    cap_scan.set(cv2.CAP_PROP_POS_FRAMES, int(ts * scan_fps))
                    ok_f, fr = cap_scan.read()
                    if ok_f and fr is not None:
                        fh, fw = fr.shape[:2]
                        if fw > 320:
                            fr = cv2.resize(fr, (320, max(2, int(fh * 320 / fw))), interpolation=cv2.INTER_AREA)
                        ok_e, buf = cv2.imencode(".jpg", fr, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
                        if ok_e:
                            parts.append(f"[t={ts:.1f}s]")
                            parts.append(types.Part.from_bytes(data=buf.tobytes(), mime_type="image/jpeg"))
            cap_scan.release()

            client = genai.Client(api_key=key)
            raw_text = _call_gemini_json(client, parts)
            raw = re.sub(r"^```(?:json)?|```$", "", (raw_text or "").strip()).strip()
            data = json.loads(raw)
            ai_moments, used_idx = [], set()
            for m in (data.get("moments") or [])[:count]:
                si = int(m.get("scene_index", -1))
                if 0 <= si < len(candidates) and si not in used_idx:
                    used_idx.add(si)
                    sc_s, sc_e = candidates[si]
                    # Keep exact shot bounds (only allow slight inward trim, never cross into neighbor clip)
                    s = max(sc_s, min(sc_e - 1.2, float(m.get("start_sec", sc_s) or sc_s)))
                    e = max(s + 1.2, min(sc_e, float(m.get("end_sec", sc_e) or sc_e)))
                else:
                    s = max(0.0, min(total_dur - 2.0, float(m.get("start_sec", 0))))
                    e = max(s + 2.5, min(total_dur, float(m.get("end_sec", s + 8.0))))
                e = min(e, s + 15.0)
                d = round(e - s, 2)
                sfx = m.get("sfx_id", default_pool[0])
                if sfx not in sfx_ids:
                    sfx = default_pool[0]
                ai_moments.append({
                    "start_sec": round(s, 2), "end_sec": round(e, 2),
                    "rank": int(m.get("rank", len(ai_moments) + 1)),
                    "label": str(m.get("label", f"Moment #{len(ai_moments) + 1}"))[:26],
                    "sfx_id": sfx,
                    "impact_sec": round(max(0.2, min(d - 0.2, float(m.get("impact_sec", d * 0.65)))), 2),
                    "reason": str(m.get("reason", ""))[:120],
                })
            if len(ai_moments) >= 2:
                ai_moments.sort(key=lambda x: x["rank"])
                for r, x in enumerate(ai_moments, 1):
                    x["rank"] = r
                moments = ai_moments
                t = data.get("title") or {}
                title.update({
                    "line1_prefix": str(t.get("line1_prefix", "Ranking ")),
                    "line1_accent": str(t.get("line1_accent", "Funniest")),
                    "line2_accent": str(t.get("line2_accent", "Viral")),
                    "line2_suffix": str(t.get("line2_suffix", " Moments")),
                })
        except Exception as e:
            print(f"⚠️ [ranking_video] Long-video AI scan fallback: {e}")
            msg = "Gemini API free-tier quota exceeded (429)" if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e) else "Gemini API temporarily overloaded (503)"
            ai_warning = f"{msg} — used fallback title & labels. You can edit them below or retry in a minute."

    # Return clips referencing the full source video with exact start_sec..end_sec so users can extend OR reduce freely
    src_fname = os.path.basename(video_path)
    clips = []
    for idx, m in enumerate(moments):
        s_sec = round(max(0.0, float(m["start_sec"])), 2)
        e_sec = round(min(total_dur, max(s_sec + 1.0, float(m["end_sec"]))), 2)
        seg_d = round(max(0.5, e_sec - s_sec), 2)
        clips.append({
            "clip_index": idx, "path": video_path, "filename": src_fname,
            "rank": m["rank"], "label": m["label"], "sfx_id": m["sfx_id"],
            "impact_sec": round(min(float(m["impact_sec"]), max(0.1, seg_d - 0.1)), 2),
            "start_sec": s_sec, "end_sec": e_sec,
            "duration": round(total_dur, 2), "reason": m.get("reason", ""),
        })
    return {"title": title, "clips": clips, "ai_warning": ai_warning}


def _render_segment(clip_path, overlay_png, out_seg, pop_sfx, impact_sfx, impact_sec,
                    start_sec=0.0, end_sec=None, trim_sec=None):
    """Render one normalized 1080x1920 30fps segment with overlay PNG and timed SFX."""
    full_dur = get_clip_duration(clip_path)
    s_sec = max(0.0, float(start_sec or 0.0))
    e_sec = float(end_sec) if end_sec and float(end_sec) > s_sec + 0.3 else full_dur
    dur = max(0.5, min(full_dur - s_sec, e_sec - s_sec))
    if trim_sec and trim_sec > 0.5:
        dur = min(dur, float(trim_sec))
    has_aud = _has_audio(clip_path)

    inputs = []
    if s_sec > 0.05:
        inputs.extend(["-ss", f"{s_sec:.3f}"])
    inputs.extend(["-i", clip_path, "-loop", "1", "-i", overlay_png])
    audio_filters = []
    mix_labels = []
    next_idx = 2

    if has_aud:
        audio_filters.append("[0:a]aresample=44100,aformat=channel_layouts=stereo,dynaudnorm=f=150:g=15,volume=0.78[a_orig]")
    else:
        inputs.extend(["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=44100:cl=stereo"])
        audio_filters.append(f"[{next_idx}:a]aformat=channel_layouts=stereo[a_orig]")
        next_idx += 1
    mix_labels.append("[a_orig]")

    if pop_sfx and os.path.exists(pop_sfx):
        inputs.extend(["-i", pop_sfx])
        audio_filters.append(
            f"[{next_idx}:a]aresample=44100,aformat=channel_layouts=stereo,"
            f"atrim=0:1.2,afade=t=out:st=0.9:d=0.3,volume=0.95[a_pop]"
        )
        mix_labels.append("[a_pop]")
        next_idx += 1

    if impact_sfx and os.path.exists(impact_sfx):
        delay_ms = max(0, int(round(min(impact_sec, max(0.0, dur - 0.1)) * 1000)))
        inputs.extend(["-i", impact_sfx])
        audio_filters.append(
            f"[{next_idx}:a]aresample=44100,aformat=channel_layouts=stereo,"
            f"adelay={delay_ms}|{delay_ms},volume=1.15[a_imp]"
        )
        mix_labels.append("[a_imp]")
        next_idx += 1

    v_filter = (
        f"[0:v]scale={OUT_W}:{VIDEO_H}:force_original_aspect_ratio=increase,"
        f"crop={OUT_W}:{VIDEO_H},pad={OUT_W}:{OUT_H}:0:{BANNER_H}:black,"
        f"fps=30,format=yuv420p[v_base];"
        f"[v_base][1:v]overlay=0:0:shortest=1[v_out]"
    )
    if len(mix_labels) > 1:
        a_filter = ";".join(audio_filters) + f";{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,alimiter=limit=0.95[a_out]"
    else:
        a_filter = ";".join(audio_filters) + ";[a_orig]anull[a_out]"

    cmd = [
        "ffmpeg", "-y", *inputs,
        "-t", f"{dur:.3f}",
        "-filter_complex", f"{v_filter};{a_filter}",
        "-map", "[v_out]", "-map", "[a_out]",
        *video_encode_args(QUALITY),
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
        "-shortest",
        out_seg,
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if res.returncode != 0:
        print(f"❌ [ranking_video] Segment failed: {res.stderr.decode(errors='ignore')[-400:]}")
        return False
    return os.path.exists(out_seg) and os.path.getsize(out_seg) > 0


def _resolve_default_transition_sfx(sfx_cache, custom_sfx_dir=None):
    """Pick a crisp real transition SFX from the user's folder if present, else built-in whoosh."""
    avail_ids = {s["id"] for s in list_available_sfx(custom_sfx_dir=custom_sfx_dir)}
    for preferred in ("123 - Bell Transition.mp3", "120 - Pop.mp3"):
        if preferred in avail_ids:
            return resolve_sfx_path(preferred, sfx_cache, custom_sfx_dir)
    return resolve_sfx_path("whoosh", sfx_cache, custom_sfx_dir)


def build_post_copy(title, clips_spec):
    """Generate a viral ready-to-post Title and Caption + Hashtags for YouTube Shorts / TikTok / Reels."""
    l1 = f"{title.get('line1_prefix', '')}{title.get('line1_accent', '')}".strip()
    l2 = f"{title.get('line2_accent', '')}{title.get('line2_suffix', '')}".strip()
    full_title = f"{l1} {l2}".strip() or "Ranking Funniest Moments"
    ordered = sorted(clips_spec or [], key=lambda c: int(c.get("rank", 99)))
    top1 = ordered[0].get("label", "") if ordered else ""
    post_title = f"{full_title} 😱 (Wait for #1!)" if len(full_title) <= 68 else full_title[:95]

    lines = [f"{full_title} 🔥", ""]
    if top1:
        lines.append(f"Did #{1} deserve the top spot? Comment your favorite! 👇")
    else:
        lines.append("Which clip should have been #1? Comment below! 👇")

    # Build clean topic hashtags from title words
    raw_words = re.findall(r"[A-Za-z0-9]+", full_title)
    stop = {"ranking", "top", "the", "and", "for", "with", "part", "ever"}
    topic_tags = []
    for w in raw_words:
        wl = w.lower()
        if len(wl) >= 3 and wl not in stop and wl not in topic_tags:
            topic_tags.append(wl)
        if len(topic_tags) >= 4:
            break
    tags = [f"#{w}" for w in topic_tags] + ["#shorts", "#viral", "#ranking", "#funny"]
    lines.append("")
    lines.append(" ".join(dict.fromkeys(tags)))
    return {
        "post_title": post_title,
        "post_caption": "\n".join(lines),
    }


def render_ranking_video(clips_spec, title, output_path, work_dir, watermark="",
                         bait_numbering=False, custom_sfx_dir=None, transition_sfx_id="auto"):
    """Render full countdown ranking video (N -> 1) with progressive labels, clip-change transition SFX, and timed SFX."""
    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    sfx_cache = os.path.join(work_dir, "sfx_cache")
    if transition_sfx_id == "none":
        trans_sfx = None
    elif not transition_sfx_id or transition_sfx_id == "auto":
        trans_sfx = _resolve_default_transition_sfx(sfx_cache, custom_sfx_dir)
    else:
        trans_sfx = resolve_sfx_path(transition_sfx_id, sfx_cache, custom_sfx_dir)
    first_pop_sfx = resolve_sfx_path("120 - Pop.mp3", sfx_cache, custom_sfx_dir) if trans_sfx else None

    # Playback order: lowest rank (N) first, up to #1 climax last
    playback = sorted(clips_spec, key=lambda c: c["rank"], reverse=True)
    revealed_ranks = set()
    segments = []

    # Pre-generate all 5 overlay PNGs (~0.1s total), then render segments in parallel (3x faster)
    tasks = []
    for step_idx, clip in enumerate(playback):
        revealed_ranks.add(clip["rank"])
        overlay_items = [
            {"rank": c["rank"], "label": c.get("label", ""), "revealed": c["rank"] in revealed_ranks}
            for c in clips_spec
        ]
        ov_png = os.path.join(work_dir, f"overlay_{step_idx}.png")
        render_overlay_png(
            ov_png, title, overlay_items, watermark=watermark,
            bait_numbering=bait_numbering, active_rank=clip["rank"],
        )
        impact_sfx = resolve_sfx_path(clip.get("sfx_id", "none"), sfx_cache, custom_sfx_dir)
        seg_path = os.path.join(work_dir, f"seg_{step_idx}.mp4")
        seg_trans_sfx = trans_sfx if step_idx > 0 else first_pop_sfx
        tasks.append((clip, ov_png, seg_path, impact_sfx, seg_trans_sfx))

    def _run_seg(t):
        clip, ov_png, seg_path, impact_sfx, seg_trans_sfx = t
        return _render_segment(
            clip["path"], ov_png, seg_path,
            pop_sfx=seg_trans_sfx, impact_sfx=impact_sfx,
            impact_sec=float(clip.get("impact_sec", 0.5)),
            start_sec=float(clip.get("start_sec", 0.0) or 0.0),
            end_sec=clip.get("end_sec"),
            trim_sec=clip.get("max_duration"),
        )

    with ThreadPoolExecutor(max_workers=min(3, max(1, len(tasks)))) as ex:
        results = list(ex.map(_run_seg, tasks))
    if not all(results):
        return False
    segments = [t[2] for t in tasks]

    concat_list = os.path.join(work_dir, "concat.txt")
    with open(concat_list, "w", encoding="utf-8") as f:
        for s in segments:
            safe_s = os.path.abspath(s).replace("\\", "/").replace("'", "'\\''")
            f.write(f"file '{safe_s}'\n")

    res = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
         "-c", "copy", *METADATA_SCRUB, "-movflags", "+faststart", output_path],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    if res.returncode != 0:
        print(f"❌ [ranking_video] Concat failed: {res.stderr.decode(errors='ignore')[-400:]}")
        return False
    ok = os.path.exists(output_path) and os.path.getsize(output_path) > 0
    if ok:
        import shutil
        shutil.rmtree(work_dir, ignore_errors=True)
    return ok
