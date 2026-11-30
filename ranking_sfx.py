"""Built-in viral sound effect synthesizer and custom SFX resolver for Ranking Video Maker."""
import os
import wave
import numpy as np

SR = 44100

BUILTIN_SFX = [
    {"id": "vine_boom", "label": "Vine Boom (Shock / Fail)"},
    {"id": "bonk", "label": "Bonk (Funny Hit / Slip)"},
    {"id": "record_scratch", "label": "Record Scratch (Plot Twist)"},
    {"id": "dramatic_hit", "label": "Dramatic Hit (Climax / #1)"},
    {"id": "whoosh", "label": "Whoosh (Fast Action)"},
    {"id": "pop", "label": "Pop (Clean Reveal)"},
    {"id": "riser", "label": "Tension Riser"},
    {"id": "ding", "label": "Bell Ding (Win / Punchline)"},
    {"id": "none", "label": "None (Original Audio Only)"},
]


def _write_wav(path, samples):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    peak = float(np.max(np.abs(samples))) or 1.0
    pcm = (np.clip(samples / max(peak, 1.0), -1.0, 1.0) * 30000).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _synth_sfx(sfx_id):
    rng = np.random.default_rng(42)
    if sfx_id == "pop":
        t = np.linspace(0, 0.14, int(SR * 0.14), endpoint=False)
        freq = 320 + 680 * (t / 0.14) ** 0.5
        return np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 28)
    if sfx_id == "whoosh":
        t = np.linspace(0, 0.28, int(SR * 0.28), endpoint=False)
        env = np.sin(np.pi * t / 0.28) ** 1.5
        noise = rng.standard_normal(len(t))
        k = np.ones(18) / 18.0
        smooth = np.convolve(noise, k, mode="same")
        sweep = np.sin(2 * np.pi * np.cumsum(180 + 700 * (t / 0.28)) / SR) * 0.25
        return (smooth * 0.8 + sweep) * env
    if sfx_id == "vine_boom":
        t = np.linspace(0, 0.75, int(SR * 0.75), endpoint=False)
        freq = 28 + 110 * np.exp(-t * 14)
        sub = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 4.5)
        punch = np.tanh(sub * 2.8) + rng.standard_normal(len(t)) * 0.25 * np.exp(-t * 45)
        return punch
    if sfx_id == "record_scratch":
        t = np.linspace(0, 0.36, int(SR * 0.36), endpoint=False)
        freq = 900 + 650 * np.sin(2 * np.pi * 11 * t) - 1200 * t
        sig = np.sin(2 * np.pi * np.cumsum(np.maximum(freq, 120)) / SR)
        grit = np.tanh(sig * 3.0) * (1.0 - t / 0.36)
        return grit
    if sfx_id == "bonk":
        t = np.linspace(0, 0.22, int(SR * 0.22), endpoint=False)
        freq = 190 + 360 * np.exp(-t * 24)
        body = np.sin(2 * np.pi * np.cumsum(freq) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(freq * 2.3) / SR)
        return np.tanh(body * 1.6) * np.exp(-t * 18)
    if sfx_id == "dramatic_hit":
        t = np.linspace(0, 0.90, int(SR * 0.90), endpoint=False)
        sub = np.sin(2 * np.pi * np.cumsum(35 + 85 * np.exp(-t * 10)) / SR)
        fifth = np.sin(2 * np.pi * 110 * t) * 0.4 + np.sin(2 * np.pi * 165 * t) * 0.35
        crack = rng.standard_normal(len(t)) * 0.45 * np.exp(-t * 32)
        return np.tanh((sub * 0.9 + fifth) * np.exp(-t * 3.2) + crack)
    if sfx_id == "riser":
        t = np.linspace(0, 0.65, int(SR * 0.65), endpoint=False)
        freq = 140 * (6.0 ** (t / 0.65))
        return np.sin(2 * np.pi * np.cumsum(freq) / SR) * (t / 0.65) ** 1.8
    if sfx_id == "ding":
        t = np.linspace(0, 0.45, int(SR * 0.45), endpoint=False)
        return (np.sin(2 * np.pi * 1046.5 * t) + 0.45 * np.sin(2 * np.pi * 2093 * t)) * np.exp(-t * 7.5)
    return None


AUDIO_EXTS = (".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac")


def get_sfx_library_dir(library_dir=None):
    return library_dir or os.environ.get("RANKING_SFX_LIBRARY_DIR", "/app/sfx_library")


def _clean_sfx_label(filename):
    stem = os.path.splitext(filename)[0]
    # Strip leading numeric index like "01 - " for cleaner display
    parts = stem.split(" - ", 1)
    return parts[1].strip() if len(parts) == 2 and parts[0].strip().isdigit() else stem


def list_available_sfx(library_dir=None, custom_sfx_dir=None):
    """List real SFX from the mounted user library folder first, then custom uploads, then built-ins."""
    items = []
    seen = set()
    lib = get_sfx_library_dir(library_dir)
    if lib and os.path.isdir(lib):
        for fname in sorted(os.listdir(lib)):
            if fname.lower().endswith(AUDIO_EXTS):
                items.append({"id": fname, "label": _clean_sfx_label(fname), "source": "library"})
                seen.add(fname)
    if custom_sfx_dir and os.path.isdir(custom_sfx_dir):
        for fname in sorted(os.listdir(custom_sfx_dir)):
            if fname.lower().endswith(AUDIO_EXTS) and fname not in seen:
                items.append({"id": fname, "label": f"Custom: {_clean_sfx_label(fname)}", "source": "custom"})
                seen.add(fname)
    items.append({"id": "none", "label": "None (Original Audio Only)", "source": "builtin"})
    if not seen:
        for b in BUILTIN_SFX:
            if b["id"] != "none":
                items.append({**b, "source": "builtin"})
    return items


def resolve_sfx_path(sfx_id, cache_dir, custom_sfx_dir=None, library_dir=None):
    """Resolve SFX from user library folder first, then custom uploads, then built-in synth."""
    if not sfx_id or sfx_id == "none":
        return None
    safe = os.path.basename(sfx_id)
    lib = get_sfx_library_dir(library_dir)
    if lib and os.path.isdir(lib):
        lib_path = os.path.join(lib, safe)
        if os.path.exists(lib_path):
            return lib_path
    if custom_sfx_dir:
        custom_path = os.path.join(custom_sfx_dir, safe)
        if os.path.exists(custom_path):
            return custom_path
    valid_ids = {s["id"] for s in BUILTIN_SFX if s["id"] != "none"}
    if sfx_id not in valid_ids:
        # Pick first real SFX from library if available, otherwise vine_boom
        if lib and os.path.isdir(lib):
            for fname in sorted(os.listdir(lib)):
                if fname.lower().endswith(AUDIO_EXTS):
                    return os.path.join(lib, fname)
        sfx_id = "vine_boom"
    path = os.path.join(cache_dir, f"{sfx_id}.wav")
    if not os.path.exists(path):
        samples = _synth_sfx(sfx_id)
        if samples is not None:
            _write_wav(path, samples)
    return path if os.path.exists(path) else None
