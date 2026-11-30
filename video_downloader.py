"""Standalone YouTube, Instagram, and TikTok video/audio downloader backed by yt-dlp."""
import ipaddress
import os
import re
import shutil
import time
from urllib.parse import urlparse
import yt_dlp

PLATFORM_HOSTS = {
    "youtube": ("youtube.com", "youtu.be", "youtube-nocookie.com"),
    "instagram": ("instagram.com", "instagr.am"),
    "tiktok": ("tiktok.com",),
}

QUALITY_OPTIONS = [
    {"id": "best_1080", "label": "Best Quality (up to 1080p MP4)"},
    {"id": "mp4_720", "label": "HD 720p (MP4, smaller file)"},
    {"id": "audio_mp3", "label": "Audio Only (MP3 192kbps)"},
]


def detect_platform(url):
    """Validate public http(s) URL and return 'youtube', 'instagram', 'tiktok', or None."""
    if not url or not isinstance(url, str):
        return None
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return None
    host = parsed.hostname.lower().strip(".")
    if host in ("localhost",) or host.endswith(".local"):
        return None
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return None
    except ValueError:
        pass
    for platform, domains in PLATFORM_HOSTS.items():
        if any(host == d or host.endswith("." + d) for d in domains):
            return platform
    return None


def get_ydl_format_opts(quality="best_1080"):
    """Return yt-dlp format & postprocessor options for the chosen quality."""
    if quality == "audio_mp3":
        return {
            "format": "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        }
    if quality == "mp4_720":
        return {
            "format": (
                "bestvideo[vcodec^=avc1][height<=720][ext=mp4]+bestaudio[ext=m4a]/"
                "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/"
                "best[height<=720][ext=mp4]/best[ext=mp4]/best"
            ),
            "merge_output_format": "mp4",
        }
    return {
        "format": (
            "bestvideo[vcodec^=avc1][height<=1080][ext=mp4]+bestaudio[ext=m4a]/"
            "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/"
            "best[height<=1080][ext=mp4]/best[ext=mp4]/best"
        ),
        "merge_output_format": "mp4",
    }


def _base_ydl_opts():
    return {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "nocheckcertificate": True,
        "socket_timeout": 30,
        "retries": 3,
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            ),
        },
    }


def probe_video_url(url):
    """Fetch video metadata (title, thumbnail, duration, uploader) without downloading."""
    platform = detect_platform(url)
    if not platform:
        raise ValueError("Unsupported URL. Please paste a YouTube, Instagram, or TikTok link.")
    opts = {**_base_ydl_opts(), "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url.strip(), download=False)
    if not info:
        raise ValueError("Could not read video information from link.")
    if "entries" in info and info["entries"]:
        info = info["entries"][0]
    return {
        "platform": platform,
        "title": (info.get("title") or "Untitled Video")[:140],
        "thumbnail": info.get("thumbnail") or "",
        "duration": int(info.get("duration") or 0),
        "uploader": info.get("uploader") or info.get("channel") or "",
        "url": url.strip(),
    }


def download_media(url, out_dir, quality="best_1080"):
    """Download video/audio from YouTube, Instagram, or TikTok and return metadata dict."""
    platform = detect_platform(url)
    if not platform:
        raise ValueError("Unsupported URL. Please paste a YouTube, Instagram, or TikTok link.")
    os.makedirs(out_dir, exist_ok=True)
    fmt_opts = get_ydl_format_opts(quality)
    opts = {
        **_base_ydl_opts(),
        **fmt_opts,
        "outtmpl": os.path.join(out_dir, "%(title).80s.%(ext)s"),
        "restrictfilenames": True,
        "overwrites": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url.strip(), download=True)
        title = (info.get("title") or "video") if isinstance(info, dict) else "video"

    ext_pref = ".mp3" if quality == "audio_mp3" else ".mp4"
    files = [
        f for f in os.listdir(out_dir)
        if not f.endswith((".part", ".ytdl", ".temp")) and os.path.isfile(os.path.join(out_dir, f))
    ]
    if not files:
        raise RuntimeError("Download completed but no media file was produced.")
    files.sort(key=lambda f: (0 if f.lower().endswith(ext_pref) else 1, -os.path.getsize(os.path.join(out_dir, f))))
    fname = files[0]
    fpath = os.path.join(out_dir, fname)
    media_type = "audio/mpeg" if fname.lower().endswith(".mp3") else "video/mp4"
    return {
        "platform": platform,
        "title": title,
        "filename": fname,
        "path": fpath,
        "size_bytes": os.path.getsize(fpath),
        "media_type": media_type,
    }


def cleanup_old_downloads(base_dir, max_age_seconds=1800):
    """Remove expired temporary download folders older than max_age_seconds."""
    if not os.path.isdir(base_dir):
        return 0
    now = time.time()
    removed = 0
    for name in os.listdir(base_dir):
        full = os.path.join(base_dir, name)
        try:
            if os.path.isdir(full) and (now - os.path.getmtime(full)) > max_age_seconds:
                shutil.rmtree(full, ignore_errors=True)
                removed += 1
        except OSError:
            pass
    return removed
