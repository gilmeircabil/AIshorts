import React, { useState } from 'react';
import { Download, Loader2, Youtube, Instagram, Music2, Link2, CheckCircle2, RefreshCw } from 'lucide-react';
import { getApiUrl } from '../config';

const QUALITIES = [
    { id: 'best_1080', label: 'Best Quality (up to 1080p MP4)' },
    { id: 'mp4_720', label: 'HD 720p (MP4, smaller file)' },
    { id: 'audio_mp3', label: 'Audio Only (MP3 192kbps)' },
];

const PLATFORM_BADGES = {
    youtube: { label: 'YouTube', cls: 'bg-red-500/15 text-red-400 border-red-500/30' },
    instagram: { label: 'Instagram', cls: 'bg-pink-500/15 text-pink-400 border-pink-500/30' },
    tiktok: { label: 'TikTok', cls: 'bg-cyan-500/15 text-cyan-400 border-cyan-500/30' },
};

function fmtDur(sec) {
    if (!sec) return '';
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${String(s).padStart(2, '0')}`;
}

function fmtSize(bytes) {
    if (!bytes) return '';
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function VideoDownloaderView() {
    const [url, setUrl] = useState('');
    const [quality, setQuality] = useState('best_1080');
    const [info, setInfo] = useState(null);
    const [result, setResult] = useState(null);
    const [isProbing, setIsProbing] = useState(false);
    const [isDownloading, setIsDownloading] = useState(false);
    const [error, setError] = useState(null);

    const handleProbe = async (e) => {
        e?.preventDefault();
        const trimmed = url.trim();
        if (!trimmed) return;
        setIsProbing(true);
        setError(null);
        setResult(null);
        try {
            const res = await fetch(getApiUrl('/api/downloader/probe'), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: trimmed }),
            });
            if (!res.ok) {
                const err = await res.json().catch(() => null);
                throw new Error(err?.detail || 'Could not read video link');
            }
            setInfo(await res.json());
        } catch (err) {
            setError(err.message || 'Failed to load video info');
            setInfo(null);
        } finally {
            setIsProbing(false);
        }
    };

    const handleDownload = async () => {
        const targetUrl = (info?.url || url).trim();
        if (!targetUrl) return;
        setIsDownloading(true);
        setError(null);
        try {
            const res = await fetch(getApiUrl('/api/downloader/fetch'), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: targetUrl, quality }),
            });
            if (!res.ok) {
                const err = await res.json().catch(() => null);
                throw new Error(err?.detail || 'Download failed');
            }
            setResult(await res.json());
        } catch (err) {
            setError(err.message || 'Download failed');
        } finally {
            setIsDownloading(false);
        }
    };

    const handleReset = () => {
        setUrl('');
        setInfo(null);
        setResult(null);
        setError(null);
    };

    const badge = info?.platform ? PLATFORM_BADGES[info.platform] : null;

    return (
        <div className="h-full overflow-y-auto custom-scrollbar w-full">
            <div className="p-4 sm:p-6 lg:p-8 pb-20 max-w-4xl mx-auto w-full space-y-6">
                <div>
                    <div className="flex items-center gap-2 mb-1">
                        <span className="badge-brass">tool</span>
                        <h1 className="font-display lowercase text-2xl text-ink">Video Downloader</h1>
                    </div>
                    <p className="text-sm text-muted">
                        Download videos or MP3 audio from <strong>YouTube</strong> (videos &amp; Shorts), <strong>Instagram</strong> (Reels &amp; posts), and <strong>TikTok</strong> directly by link.
                    </p>
                </div>

                {/* Supported platforms pills */}
                <div className="flex flex-wrap gap-2 text-xs">
                    <span className="px-2.5 py-1 rounded-full bg-red-500/10 border border-red-500/25 text-red-400 flex items-center gap-1.5">
                        <Youtube size={13} /> YouTube &amp; Shorts
                    </span>
                    <span className="px-2.5 py-1 rounded-full bg-pink-500/10 border border-pink-500/25 text-pink-400 flex items-center gap-1.5">
                        <Instagram size={13} /> Instagram Reels
                    </span>
                    <span className="px-2.5 py-1 rounded-full bg-cyan-500/10 border border-cyan-500/25 text-cyan-400 flex items-center gap-1.5">
                        <Music2 size={13} /> TikTok
                    </span>
                </div>

                {error && (
                    <div className="p-3 bg-red-500/10 border border-red-500/30 rounded-input text-red-400 text-xs">
                        {error}
                    </div>
                )}

                {/* Link input card */}
                <div className="bg-paper2 border border-rule rounded-card p-5 space-y-4">
                    <form onSubmit={handleProbe} className="flex flex-col sm:flex-row gap-2">
                        <div className="relative flex-1">
                            <Link2 size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
                            <input
                                type="text"
                                value={url}
                                onChange={(e) => setUrl(e.target.value)}
                                placeholder="Paste YouTube, Instagram Reel, or TikTok URL..."
                                className="input-field w-full pl-9"
                                disabled={isProbing || isDownloading}
                            />
                        </div>
                        <button
                            type="submit"
                            disabled={!url.trim() || isProbing || isDownloading}
                            className="btn-ghost px-4 py-2 border border-rule2 text-xs flex items-center justify-center gap-1.5 shrink-0"
                        >
                            {isProbing ? <Loader2 size={14} className="animate-spin" /> : null}
                            <span>{isProbing ? 'Checking...' : 'Preview Info'}</span>
                        </button>
                        <button
                            type="button"
                            onClick={handleDownload}
                            disabled={!url.trim() || isProbing || isDownloading}
                            className="btn-primary px-4 py-2 flex items-center justify-center gap-1.5 shrink-0"
                        >
                            {isDownloading ? <Loader2 size={15} className="animate-spin text-brassink" /> : <Download size={15} />}
                            <span>{isDownloading ? 'Downloading...' : 'Download'}</span>
                        </button>
                    </form>

                    {/* Quality selector */}
                    <div className="flex flex-wrap items-center gap-2 text-xs">
                        <span className="text-muted">Quality:</span>
                        {QUALITIES.map((q) => (
                            <button
                                key={q.id}
                                type="button"
                                onClick={() => setQuality(q.id)}
                                disabled={isDownloading}
                                className={`px-3 py-1.5 rounded-input border transition-colors ${
                                    quality === q.id
                                        ? 'border-brass bg-paper3 text-ink font-medium'
                                        : 'border-rule2 text-muted hover:text-ink'
                                }`}
                            >
                                {q.label}
                            </button>
                        ))}
                    </div>
                </div>

                {/* Probed video info preview */}
                {info && !result && (
                    <div className="bg-paper2 border border-rule rounded-card p-5 flex flex-col sm:flex-row gap-4 items-start">
                        {info.thumbnail && (
                            <img
                                src={info.thumbnail}
                                alt={info.title}
                                className="w-full sm:w-44 aspect-video object-cover rounded-input border border-rule bg-black shrink-0"
                            />
                        )}
                        <div className="flex-1 min-w-0 space-y-2">
                            <div className="flex items-center gap-2 flex-wrap">
                                {badge && (
                                    <span className={`px-2 py-0.5 text-[10px] rounded-full border font-medium ${badge.cls}`}>
                                        {badge.label}
                                    </span>
                                )}
                                {info.duration > 0 && (
                                    <span className="text-xs font-mono text-muted">{fmtDur(info.duration)}</span>
                                )}
                                {info.uploader && (
                                    <span className="text-xs text-muted truncate">by {info.uploader}</span>
                                )}
                            </div>
                            <h3 className="text-sm font-semibold text-ink leading-snug">{info.title}</h3>
                            <div className="pt-1">
                                <button
                                    type="button"
                                    onClick={handleDownload}
                                    disabled={isDownloading}
                                    className="btn-primary px-5 py-2 flex items-center gap-2 text-xs"
                                >
                                    {isDownloading ? <Loader2 size={14} className="animate-spin text-brassink" /> : <Download size={14} />}
                                    <span>{isDownloading ? 'Downloading...' : `Download ${QUALITIES.find((q) => q.id === quality)?.label}`}</span>
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                {/* Ready download result */}
                {result && (
                    <div className="bg-paper2 border border-brass/40 rounded-card p-5 space-y-4">
                        <div className="flex items-center justify-between gap-2 flex-wrap">
                            <div className="flex items-center gap-2 text-brass">
                                <CheckCircle2 size={18} />
                                <h3 className="font-display lowercase text-base text-ink">Ready to Save</h3>
                                <span className="text-xs font-mono text-muted">({fmtSize(result.size_bytes)})</span>
                            </div>
                            <button onClick={handleReset} className="text-xs text-muted hover:text-ink flex items-center gap-1">
                                <RefreshCw size={12} /> Download Another
                            </button>
                        </div>

                        <p className="text-xs text-ink font-medium truncate">{result.title}</p>

                        {result.media_type === 'audio/mpeg' ? (
                            <audio src={getApiUrl(result.file_url)} controls className="w-full" />
                        ) : (
                            <div className="bg-black rounded-input border border-rule overflow-hidden max-h-[420px] flex items-center justify-center">
                                <video
                                    src={getApiUrl(result.file_url)}
                                    controls
                                    playsInline
                                    className="max-h-[420px] w-full object-contain"
                                />
                            </div>
                        )}

                        <a
                            href={getApiUrl(result.file_url)}
                            download={result.filename}
                            className="btn-primary w-full py-2.5 flex items-center justify-center gap-2"
                        >
                            <Download size={16} />
                            <span>Save {result.filename}</span>
                        </a>
                    </div>
                )}
            </div>
        </div>
    );
}
