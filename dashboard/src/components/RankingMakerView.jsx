import React, { useState, useEffect, useRef } from 'react';
import { Upload, Sparkles, Download, Loader2, RefreshCw, Youtube, Plus, Trash2, ArrowUp, ArrowDown, Volume2, Trophy, Play, ChevronDown, Copy, Check, History } from 'lucide-react';
import { getApiUrl } from '../config';

let _activePreviewAudio = null;
function playSfxPreview(sfxId) {
    if (_activePreviewAudio) {
        try { _activePreviewAudio.pause(); _activePreviewAudio.currentTime = 0; } catch { /* ignore */ }
        _activePreviewAudio = null;
    }
    if (!sfxId || sfxId === 'none' || sfxId === 'auto') return;
    const audio = new Audio(getApiUrl(`/api/ranking/sfx/preview/${encodeURIComponent(sfxId)}`));
    _activePreviewAudio = audio;
    audio.play().catch(() => {});
}

function SfxPicker({ value, options, onChange, includeAuto = false }) {
    const [open, setOpen] = useState(false);
    const [query, setQuery] = useState('');
    const [playingId, setPlayingId] = useState('');
    const wrapRef = useRef(null);

    useEffect(() => {
        if (!open) return;
        const onDocClick = (e) => {
            if (wrapRef.current && !wrapRef.current.contains(e.target)) setOpen(false);
        };
        document.addEventListener('mousedown', onDocClick);
        return () => document.removeEventListener('mousedown', onDocClick);
    }, [open]);

    const allOpts = includeAuto ? [{ id: 'auto', label: 'Auto (Bell Transition / Pop)' }, ...options] : options;
    const current = allOpts.find((o) => o.id === value) || allOpts[0] || { id: value, label: value || 'None' };
    const filtered = query.trim()
        ? allOpts.filter((o) => o.label.toLowerCase().includes(query.trim().toLowerCase()))
        : allOpts;

    const triggerPlay = (id) => {
        setPlayingId(id);
        playSfxPreview(id);
    };

    return (
        <div ref={wrapRef} className="relative flex-1 min-w-[160px]" onClick={(e) => e.stopPropagation()}>
            <button
                type="button"
                onClick={() => { setOpen((v) => !v); setQuery(''); }}
                className="input-field w-full py-1 px-2.5 text-xs flex items-center justify-between gap-2 text-left"
            >
                <span className="truncate text-ink">{current.label}</span>
                <ChevronDown size={13} className="text-muted shrink-0" />
            </button>
            {open && (
                <div className="absolute left-0 right-0 mt-1 z-50 bg-paper2 border border-rule rounded-input shadow-xl overflow-hidden">
                    <div className="p-1.5 border-b border-rule">
                        <input
                            type="text"
                            autoFocus
                            value={query}
                            onChange={(e) => setQuery(e.target.value)}
                            placeholder="Search SFX..."
                            className="input-field w-full py-1 px-2 text-xs"
                        />
                    </div>
                    <div className="max-h-56 overflow-y-auto custom-scrollbar">
                        {filtered.map((opt) => {
                            const playable = opt.id !== 'none' && opt.id !== 'auto';
                            const isSel = opt.id === value;
                            return (
                                <div
                                    key={opt.id}
                                    onClick={() => {
                                        onChange(opt.id);
                                        if (playable) triggerPlay(opt.id);
                                        setOpen(false);
                                    }}
                                    className={`px-2.5 py-1.5 text-xs flex items-center justify-between gap-2 cursor-pointer transition-colors ${
                                        isSel ? 'bg-brass/20 text-ink font-medium' : 'text-ink2 hover:bg-paper3'
                                    }`}
                                >
                                    <span className="truncate">{opt.label}</span>
                                    {playable && (
                                        <button
                                            type="button"
                                            onClick={(e) => { e.stopPropagation(); triggerPlay(opt.id); }}
                                            className={`p-1 rounded hover:bg-brass/25 shrink-0 ${playingId === opt.id ? 'text-brass' : 'text-muted'}`}
                                            title="Play preview without closing"
                                        >
                                            <Play size={11} />
                                        </button>
                                    )}
                                </div>
                            );
                        })}
                        {!filtered.length && (
                            <div className="px-3 py-2 text-xs text-muted text-center">No matching SFX</div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}

const RANK_TEXT_COLORS = {
    1: 'text-yellow-400',
    2: 'text-orange-400',
    3: 'text-red-500',
    4: 'text-white',
    5: 'text-white',
};

function TimecodeInput({ seconds, onChange, size = 'md' }) {
    const total = Math.max(0, Math.round(Number(seconds) || 0));
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    const hRef = useRef(null);
    const mRef = useRef(null);
    const sRef = useRef(null);

    const setPart = (part, raw, nextRef) => {
        const digits = raw.replace(/\D/g, '').slice(-2);
        const val = parseInt(digits || '0', 10);
        const nh = part === 'h' ? Math.min(99, val) : h;
        const nm = part === 'm' ? Math.min(59, val) : m;
        const ns = part === 's' ? Math.min(59, val) : s;
        onChange(nh * 3600 + nm * 60 + ns);
        if (digits.length === 2 && nextRef?.current) nextRef.current.select();
    };

    const segCls = size === 'sm'
        ? 'w-5 bg-transparent text-center font-mono tabular-nums text-xs text-ink outline-none'
        : 'w-8 bg-transparent text-center font-mono tabular-nums text-xl tracking-wider text-ink outline-none';
    const colonCls = size === 'sm' ? 'font-mono text-xs text-muted select-none' : 'font-mono text-xl text-muted select-none';

    return (
        <div className={`inline-flex items-center border-b border-rule2 focus-within:border-brass transition-colors ${size === 'sm' ? 'pb-0.5 px-1' : 'pb-1.5 px-2'}`}>
            <input ref={hRef} type="text" inputMode="numeric" value={String(h).padStart(2, '0')} onFocus={(e) => e.target.select()} onChange={(e) => setPart('h', e.target.value, mRef)} className={segCls} aria-label="Hours" />
            <span className={colonCls}>:</span>
            <input ref={mRef} type="text" inputMode="numeric" value={String(m).padStart(2, '0')} onFocus={(e) => e.target.select()} onChange={(e) => setPart('m', e.target.value, sRef)} className={segCls} aria-label="Minutes" />
            <span className={colonCls}>:</span>
            <input ref={sRef} type="text" inputMode="numeric" value={String(s).padStart(2, '0')} onFocus={(e) => e.target.select()} onChange={(e) => setPart('s', e.target.value, null)} className={segCls} aria-label="Seconds" />
        </div>
    );
}

export default function RankingMakerView({ apiKey = '' }) {
    const [files, setFiles] = useState([]);
    const [urlInput, setUrlInput] = useState('');
    const [urls, setUrls] = useState([]);
    const [sourceStartSec, setSourceStartSec] = useState(0);
    const [sourceEndSec, setSourceEndSec] = useState(0);
    const [sfxList, setSfxList] = useState([]);

    const [rankingId, setRankingId] = useState('');
    const [title, setTitle] = useState({
        line1_prefix: 'Ranking ',
        line1_accent: 'Funniest',
        line1_accent_color: '#FF2E2E',
        line2_accent: 'Waterpark',
        line2_accent_color: '#38E8FF',
        line2_suffix: ' Fails',
    });
    const [clips, setClips] = useState([]);
    const [selectedIdx, setSelectedIdx] = useState(0);
    const [watermark, setWatermark] = useState('');
    const [baitNumbering, setBaitNumbering] = useState(false);
    const [transitionSfxId, setTransitionSfxId] = useState('auto');

    const [isAnalyzing, setIsAnalyzing] = useState(false);
    const [isRendering, setIsRendering] = useState(false);
    const [isUploadingSfx, setIsUploadingSfx] = useState(false);
    const [result, setResult] = useState(null);
    const [postTitle, setPostTitle] = useState('');
    const [postCaption, setPostCaption] = useState('');
    const [copiedField, setCopiedField] = useState('');
    const [aiWarning, setAiWarning] = useState('');
    const [error, setError] = useState(null);
    const [historySessions, setHistorySessions] = useState([]);
    const [showHistory, setShowHistory] = useState(false);

    const fileInputRef = useRef(null);
    const sfxInputRef = useRef(null);
    const previewVideoRef = useRef(null);

    const totalQueued = files.length + urls.length;

    const loadHistory = () => {
        fetch(getApiUrl('/api/ranking/history'))
            .then((r) => (r.ok ? r.json() : null))
            .then((d) => { if (d?.sessions) setHistorySessions(d.sessions); })
            .catch(() => {});
    };

    useEffect(() => {
        loadHistory();
        fetch(getApiUrl('/api/ranking/sfx'))
            .then((r) => (r.ok ? r.json() : null))
            .then((d) => {
                if (d?.sfx) {
                    setSfxList(d.sfx);
                    const pref = d.sfx.find((s) => s.id === '123 - Bell Transition.mp3' || s.id === '120 - Pop.mp3');
                    if (pref) setTransitionSfxId(pref.id);
                }
            })
            .catch(() => {});
    }, []);

    // Keep the left 9:16 preview synced to the selected clip's start_sec..end_sec window
    useEffect(() => {
        const activeClip = clips[selectedIdx];
        const v = previewVideoRef.current;
        if (!activeClip || !v || result) return;
        const s = Number(activeClip.start_sec) || 0;
        if (Math.abs(v.currentTime - s) > 0.4) {
            v.currentTime = s;
        }
        v.play().catch(() => {});
    }, [selectedIdx, clips, result]);

    const addFiles = (fileList) => {
        const incoming = Array.from(fileList || []).filter((f) => f.type.startsWith('video/') || /\.(mp4|mov|webm|mkv)$/i.test(f.name));
        if (!incoming.length) return;
        setFiles((prev) => [...prev, ...incoming].slice(0, Math.max(0, 5 - urls.length)));
        setError(null);
    };

    const addUrl = (e) => {
        e?.preventDefault();
        const trimmed = urlInput.trim();
        if (!trimmed || totalQueued >= 5) return;
        setUrls((prev) => [...prev, trimmed]);
        setUrlInput('');
        setError(null);
    };

    const handleUploadCustomSfx = async (file) => {
        if (!file) return;
        setIsUploadingSfx(true);
        try {
            const fd = new FormData();
            fd.append('file', file);
            const res = await fetch(getApiUrl('/api/ranking/sfx/upload'), { method: 'POST', body: fd });
            if (!res.ok) throw new Error((await res.text()) || 'Failed to upload SFX');
            const data = await res.json();
            setSfxList((prev) => [...prev.filter((s) => s.id !== data.id), { id: data.id, label: data.label, custom: true }]);
        } catch (err) {
            setError(err.message || 'SFX upload failed');
        } finally {
            setIsUploadingSfx(false);
        }
    };

    const handleAnalyze = async () => {
        if (totalQueued < 1) {
            setError('Please add 1 long video (to auto-split into 5 moments) or 2–5 clips.');
            return;
        }
        setIsAnalyzing(true);
        setError(null);
        setResult(null);
        try {
            const fd = new FormData();
            files.forEach((f) => fd.append('files', f));
            fd.append('urls', JSON.stringify(urls));
            if (apiKey) fd.append('api_key', apiKey);
            if (sourceStartSec > 0) fd.append('source_start', String(sourceStartSec));
            if (sourceEndSec > 0) fd.append('source_end', String(sourceEndSec));

            const res = await fetch(getApiUrl('/api/ranking/analyze'), { method: 'POST', body: fd });
            if (!res.ok) throw new Error((await res.text()) || 'Failed to analyze clips');
            const data = await res.json();
            setRankingId(data.ranking_id);
            setTitle(data.title);
            setClips(data.clips);
            setAiWarning(data.ai_warning || '');
            setSelectedIdx(0);
        } catch (err) {
            setError(err.message || 'Error analyzing clips');
        } finally {
            setIsAnalyzing(false);
        }
    };

    const moveClip = (idx, dir) => {
        const target = idx + dir;
        if (target < 0 || target >= clips.length) return;
        setClips((prev) => {
            const next = [...prev];
            [next[idx], next[target]] = [next[target], next[idx]];
            return next.map((c, i) => ({ ...c, rank: i + 1 }));
        });
    };

    const updateClip = (idx, patch) => {
        setClips((prev) => prev.map((c, i) => (i === idx ? { ...c, ...patch } : c)));
    };

    const handleReanalyze = async () => {
        if (!rankingId || !clips.length) return;
        setIsAnalyzing(true);
        setError(null);
        try {
            const res = await fetch(getApiUrl('/api/ranking/reanalyze'), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    ranking_id: rankingId,
                    filenames: clips.map((c) => c.filename),
                    api_key: apiKey || '',
                }),
            });
            if (!res.ok) throw new Error((await res.text()) || 'Failed to re-analyze');
            const data = await res.json();
            setTitle(data.title);
            setClips(data.clips);
            setAiWarning(data.ai_warning || '');
            setSelectedIdx(0);
        } catch (err) {
            setError(err.message || 'Re-analyze failed');
        } finally {
            setIsAnalyzing(false);
        }
    };

    const handleRender = async () => {
        if (!rankingId || !clips.length) return;
        setIsRendering(true);
        setError(null);
        try {
            const res = await fetch(getApiUrl('/api/ranking/render'), {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    ranking_id: rankingId,
                    title,
                    clips,
                    watermark,
                    bait_numbering: baitNumbering,
                    transition_sfx_id: transitionSfxId,
                }),
            });
            if (!res.ok) throw new Error((await res.text()) || 'Failed to render ranking video');
            const rendered = await res.json();
            setResult(rendered);
            setPostTitle(rendered.post_title || '');
            setPostCaption(rendered.post_caption || '');
            setCopiedField('');
            loadHistory();
        } catch (err) {
            setError(err.message || 'Render failed');
        } finally {
            setIsRendering(false);
        }
    };

    const handleReopenSession = (sess) => {
        setRankingId(sess.ranking_id);
        if (sess.title) setTitle(sess.title);
        setClips(sess.clips || []);
        setSelectedIdx(0);
        setWatermark(sess.watermark || '');
        setBaitNumbering(Boolean(sess.bait_numbering));
        if (sess.transition_sfx_id) setTransitionSfxId(sess.transition_sfx_id);
        setResult(sess.result || null);
        setPostTitle(sess.result?.post_title || '');
        setPostCaption(sess.result?.post_caption || '');
        setAiWarning(sess.ai_warning || '');
        setError(null);
        setShowHistory(false);
    };

    const handleDeleteSession = async (id) => {
        try {
            await fetch(getApiUrl(`/api/ranking/history/${encodeURIComponent(id)}`), { method: 'DELETE' });
            setHistorySessions((prev) => prev.filter((s) => s.ranking_id !== id));
            if (rankingId === id) handleReset();
        } catch { /* ignore */ }
    };

    const handleReset = () => {
        setFiles([]);
        setUrls([]);
        setUrlInput('');
        setRankingId('');
        setClips([]);
        setResult(null);
        setError(null);
        loadHistory();
    };

    const displayRank = (rank) => {
        if (baitNumbering && clips.length === 5) return { 4: 6, 5: 4 }[rank] || rank;
        return rank;
    };

    return (
        <div className="h-full overflow-y-auto custom-scrollbar w-full">
            <div className="p-4 sm:p-6 lg:p-8 pb-20 max-w-6xl mx-auto w-full">
            <div className="mb-6 flex flex-wrap items-start justify-between gap-3">
                <div>
                    <div className="flex items-center gap-2 mb-1">
                        <span className="badge-brass">studio</span>
                        <h1 className="font-display lowercase text-2xl text-ink">Ranking Video Maker</h1>
                    </div>
                    <p className="text-sm text-muted">
                        Upload <strong>1 long video</strong> (AI auto-splits the top 5 funniest/impact moments) OR <strong>2–5 clips</strong> / YouTube links. AI ranks them #5 → #1, writes labels + emojis, and mixes timed SFX.
                    </p>
                </div>
                {historySessions.length > 0 && (
                    <button
                        type="button"
                        onClick={() => { loadHistory(); setShowHistory((v) => !v); }}
                        className="btn-ghost px-3 py-2 border border-rule2 text-xs flex items-center gap-1.5 shrink-0"
                    >
                        <History size={14} />
                        <span>{showHistory ? 'Hide History' : `History (${historySessions.length})`}</span>
                    </button>
                )}
            </div>

            {showHistory && historySessions.length > 0 && (
                <div className="mb-6 bg-paper2 border border-rule rounded-card p-4 space-y-2.5">
                    <div className="flex items-center justify-between">
                        <p className="eyebrow">Saved Ranking Sessions ({historySessions.length})</p>
                        <span className="text-[11px] font-mono text-muted">
                            {historySessions.reduce((acc, s) => acc + (s.size_mb || 0), 0).toFixed(1)} MB total
                        </span>
                    </div>
                    <div className="space-y-2 max-h-64 overflow-y-auto custom-scrollbar">
                        {historySessions.map((sess) => {
                            const t = sess.title || {};
                            const label = `${t.line1_prefix || ''}${t.line1_accent || ''} ${t.line2_accent || ''}${t.line2_suffix || ''}`.trim() || sess.ranking_id;
                            return (
                                <div key={sess.ranking_id} className="flex items-center justify-between gap-3 bg-paper3/50 border border-rule2 rounded-input px-3 py-2 text-xs">
                                    <div className="min-w-0 flex-1">
                                        <div className="flex items-center gap-2">
                                            <span className="font-medium text-ink truncate">{label}</span>
                                            <span className={`px-1.5 py-0.5 text-[10px] rounded ${sess.result ? 'bg-ok/15 text-ok' : 'bg-paper2 text-muted'}`}>
                                                {sess.result ? 'Rendered' : 'Draft'}
                                            </span>
                                            <span className="text-[10px] font-mono text-muted">{sess.size_mb ?? 0} MB</span>
                                        </div>
                                        <p className="text-[11px] text-muted truncate">
                                            {(sess.clips || []).length} clips · {sess.updated_at ? new Date(sess.updated_at * 1000).toLocaleString() : ''}
                                        </p>
                                    </div>
                                    <div className="flex items-center gap-1.5 shrink-0">
                                        <button
                                            type="button"
                                            onClick={() => handleReopenSession(sess)}
                                            className="btn-primary px-3 py-1 text-xs"
                                        >
                                            Reopen
                                        </button>
                                        <button
                                            type="button"
                                            onClick={() => handleDeleteSession(sess.ranking_id)}
                                            className="p-1.5 rounded border border-rule2 text-muted hover:text-red-400"
                                            title="Delete session & free storage"
                                        >
                                            <Trash2 size={13} />
                                        </button>
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            )}

            {error && (
                <div className="mb-4 p-3 bg-red-500/10 border border-red-500/30 rounded-input text-red-400 text-xs">
                    {error}
                </div>
            )}
            {aiWarning && (
                <div className="mb-4 p-3 bg-amber-500/10 border border-amber-500/30 rounded-input text-amber-300 text-xs">
                    {aiWarning}
                </div>
            )}

            {/* STEP 1: Input 2-5 clips */}
            {!rankingId && (
                <div className="space-y-5">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div
                            onDragOver={(e) => e.preventDefault()}
                            onDrop={(e) => { e.preventDefault(); addFiles(e.dataTransfer.files); }}
                            onClick={() => fileInputRef.current?.click()}
                            className="border-2 border-dashed border-rule hover:border-brass/50 bg-paper2/50 rounded-card p-7 text-center cursor-pointer transition-colors flex flex-col items-center justify-center min-h-[190px]"
                        >
                            <input
                                ref={fileInputRef}
                                type="file"
                                accept="video/*"
                                multiple
                                className="hidden"
                                onChange={(e) => addFiles(e.target.files)}
                            />
                            <Upload size={22} className="text-brass mb-2" />
                            <p className="font-display lowercase text-ink text-base">Drop 1 long video or up to 5 clips</p>
                            <p className="text-xs text-muted mt-1">1 video = auto-split into 5 moments · 2–5 clips = rank directly ({totalQueued}/5)</p>
                        </div>

                        <div className="bg-paper2 border border-rule rounded-card p-5 flex flex-col justify-between">
                            <div>
                                <div className="flex items-center gap-2 text-ink text-sm font-medium mb-2">
                                    <Youtube size={17} className="text-red-500" />
                                    <span>Or add YouTube / Shorts Links</span>
                                </div>
                                <form onSubmit={addUrl} className="flex gap-2">
                                    <input
                                        type="text"
                                        value={urlInput}
                                        onChange={(e) => setUrlInput(e.target.value)}
                                        placeholder="https://youtube.com/shorts/..."
                                        className="input-field flex-1 text-xs"
                                        disabled={totalQueued >= 5}
                                    />
                                    <button
                                        type="submit"
                                        disabled={!urlInput.trim() || totalQueued >= 5}
                                        className="btn-ghost px-3 border border-rule2 text-xs flex items-center gap-1"
                                    >
                                        <Plus size={13} /> Add
                                    </button>
                                </form>
                            </div>
                            <p className="text-[11px] text-muted mt-3">
                                Tip: Mix local files and YouTube links freely. Best results with 5 short clips (3–10s each).
                            </p>
                        </div>
                    </div>

                    {totalQueued > 0 && (
                        <div className="bg-paper2 border border-rule rounded-card p-4 space-y-2">
                            <div className="flex items-center justify-between">
                                <p className="eyebrow">Queued Clips ({totalQueued}/5)</p>
                                <button onClick={handleReset} className="text-xs text-muted hover:text-red-400">Clear all</button>
                            </div>
                            <div className="space-y-1.5">
                                {files.map((f, idx) => (
                                    <div key={`f-${idx}`} className="flex items-center justify-between bg-paper3/60 px-3 py-2 rounded-input text-xs">
                                        <span className="truncate text-ink">{idx + 1}. {f.name}</span>
                                        <button onClick={() => setFiles((p) => p.filter((_, i) => i !== idx))} className="text-muted hover:text-red-400">
                                            <Trash2 size={13} />
                                        </button>
                                    </div>
                                ))}
                                {urls.map((u, idx) => (
                                    <div key={`u-${idx}`} className="flex items-center justify-between bg-paper3/60 px-3 py-2 rounded-input text-xs">
                                        <span className="truncate text-ink">{files.length + idx + 1}. {u}</span>
                                        <button onClick={() => setUrls((p) => p.filter((_, i) => i !== idx))} className="text-muted hover:text-red-400">
                                            <Trash2 size={13} />
                                        </button>
                                    </div>
                                ))}
                            </div>

                            <div className="grid grid-cols-2 gap-4 pt-3 pb-1">
                                <div className="bg-paper3/40 border border-rule2 rounded-input px-4 py-3 flex flex-col items-center">
                                    <p className="eyebrow mb-1.5">start time</p>
                                    <TimecodeInput seconds={sourceStartSec} onChange={setSourceStartSec} />
                                </div>
                                <div className="bg-paper3/40 border border-rule2 rounded-input px-4 py-3 flex flex-col items-center">
                                    <p className="eyebrow mb-1.5">end time (00:00:00 = full)</p>
                                    <TimecodeInput seconds={sourceEndSec} onChange={setSourceEndSec} />
                                </div>
                            </div>

                            <button
                                onClick={handleAnalyze}
                                disabled={isAnalyzing || totalQueued < 1}
                                className="btn-primary w-full py-2.5 mt-3 flex items-center justify-center gap-2"
                            >
                                {isAnalyzing ? (
                                    <>
                                        <Loader2 size={16} className="animate-spin text-brassink" />
                                        <span>{totalQueued === 1 ? 'Finding Top 5 Impact Moments...' : 'Downloading & AI-Ranking Clips...'}</span>
                                    </>
                                ) : (
                                    <>
                                        <Sparkles size={16} />
                                        <span>{totalQueued === 1 ? 'Auto-Split into Top 5 Moments & Rank' : `Analyze & Auto-Rank (${totalQueued} Clips)`}</span>
                                    </>
                                )}
                            </button>
                        </div>
                    )}
                </div>
            )}

            {/* STEP 2 & 3: Review/Edit Plan OR Final Rendered Video */}
            {rankingId && (
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
                    {/* Left: Live 9:16 Preview or Final Video */}
                    <div className="lg:col-span-5 flex flex-col items-center">
                        <div className="w-full max-w-[330px] bg-black rounded-card border border-rule overflow-hidden relative aspect-[9/16] flex flex-col">
                            {result ? (
                                <video
                                    src={getApiUrl(result.video_url)}
                                    controls
                                    autoPlay
                                    playsInline
                                    className="w-full h-full object-contain"
                                />
                            ) : (
                                <>
                                    {/* Top Black Title Header Preview */}
                                    <div className="h-[18%] bg-black flex flex-col items-center justify-center px-3 text-center leading-tight shrink-0">
                                        <div className="font-extrabold text-base tracking-tight">
                                            <span className="text-white">{title.line1_prefix}</span>
                                            <span style={{ color: title.line1_accent_color || '#FF2E2E' }}>{title.line1_accent}</span>
                                        </div>
                                        <div className="font-extrabold text-base tracking-tight">
                                            <span style={{ color: title.line2_accent_color || '#38E8FF' }}>{title.line2_accent}</span>
                                            <span className="text-white">{title.line2_suffix}</span>
                                        </div>
                                    </div>
                                    {/* Clip Preview + Persistent Ranking Overlay */}
                                    <div className="flex-1 relative overflow-hidden bg-zinc-900">
                                        {(() => {
                                            const activeClip = clips[selectedIdx] || clips[0];
                                            const activeRank = activeClip?.rank ?? 1;
                                            return (
                                                <>
                                                    {activeClip?.preview_url && (
                                                        <video
                                                            ref={previewVideoRef}
                                                            key={activeClip.preview_url}
                                                            src={getApiUrl(activeClip.preview_url)}
                                                            controls
                                                            muted
                                                            autoPlay
                                                            playsInline
                                                            onLoadedMetadata={(e) => {
                                                                e.currentTarget.currentTime = Number(activeClip.start_sec) || 0;
                                                            }}
                                                            onTimeUpdate={(e) => {
                                                                const s = Number(activeClip.start_sec) || 0;
                                                                const end = Number(activeClip.end_sec) || activeClip.duration || 9999;
                                                                if (e.currentTarget.currentTime >= end || e.currentTarget.currentTime < s - 0.5) {
                                                                    e.currentTarget.currentTime = s;
                                                                }
                                                            }}
                                                            className="w-full h-full object-cover opacity-90"
                                                        />
                                                    )}
                                                    <div className="absolute left-3 top-[24%] bottom-[16%] flex flex-col justify-between pointer-events-none">
                                                        {clips.map((c) => {
                                                            const revealed = c.rank >= activeRank;
                                                            const isCurr = c.rank === activeRank;
                                                            return (
                                                                <div key={c.rank} className="flex items-center gap-1.5 drop-shadow-[0_2px_2px_rgba(0,0,0,0.95)]">
                                                                    <span className={`font-extrabold text-sm ${RANK_TEXT_COLORS[c.rank] || 'text-white'}`}>
                                                                        {displayRank(c.rank)}.
                                                                    </span>
                                                                    {revealed && (
                                                                        <span className={`font-extrabold ${isCurr ? 'text-sm text-white' : 'text-xs text-white/85'}`}>
                                                                            {c.label}
                                                                        </span>
                                                                    )}
                                                                </div>
                                                            );
                                                        })}
                                                    </div>
                                                </>
                                            );
                                        })()}
                                        {watermark && (
                                            <div className="absolute bottom-5 inset-x-0 text-center text-[10px] font-bold text-white/80 drop-shadow pointer-events-none">
                                                {watermark}
                                            </div>
                                        )}
                                    </div>
                                </>
                            )}
                        </div>

                        <div className="mt-3 flex gap-3 text-xs text-muted">
                            <button onClick={handleReset} className="hover:text-ink flex items-center gap-1">
                                <RefreshCw size={12} /> Start Over
                            </button>
                            {result && (
                                <button onClick={() => setResult(null)} className="text-brass hover:underline">
                                    Edit Ranks &amp; Re-Render
                                </button>
                            )}
                        </div>
                    </div>

                    {/* Right: Controls */}
                    <div className="lg:col-span-7 space-y-4">
                        {result ? (
                            <div className="bg-paper2 border border-brass/40 rounded-card p-6 space-y-4">
                                <div className="flex items-center gap-2 text-brass">
                                    <Trophy size={20} />
                                    <h3 className="font-display lowercase text-lg text-ink">Ranking Video Ready!</h3>
                                </div>
                                <p className="text-xs text-muted">
                                    All {clips.length} clips have been rendered in countdown order (#{clips.length} → #1) with progressive labels, emojis, and timed sound effects.
                                </p>

                                {/* Ready-to-Post Title & Caption */}
                                <div className="space-y-3 pt-1 border-t border-rule">
                                    <div>
                                        <div className="flex items-center justify-between mb-1">
                                            <p className="eyebrow">Post Title</p>
                                            <button
                                                type="button"
                                                onClick={() => {
                                                    navigator.clipboard?.writeText(postTitle).catch(() => {});
                                                    setCopiedField('title');
                                                    setTimeout(() => setCopiedField(''), 1800);
                                                }}
                                                className="text-xs text-brass hover:underline flex items-center gap-1"
                                            >
                                                {copiedField === 'title' ? <Check size={12} /> : <Copy size={12} />}
                                                <span>{copiedField === 'title' ? 'Copied!' : 'Copy Title'}</span>
                                            </button>
                                        </div>
                                        <input
                                            type="text"
                                            value={postTitle}
                                            onChange={(e) => setPostTitle(e.target.value)}
                                            className="input-field w-full text-xs"
                                        />
                                    </div>
                                    <div>
                                        <div className="flex items-center justify-between mb-1">
                                            <p className="eyebrow">Caption &amp; Hashtags</p>
                                            <button
                                                type="button"
                                                onClick={() => {
                                                    navigator.clipboard?.writeText(postCaption).catch(() => {});
                                                    setCopiedField('caption');
                                                    setTimeout(() => setCopiedField(''), 1800);
                                                }}
                                                className="text-xs text-brass hover:underline flex items-center gap-1"
                                            >
                                                {copiedField === 'caption' ? <Check size={12} /> : <Copy size={12} />}
                                                <span>{copiedField === 'caption' ? 'Copied!' : 'Copy Caption'}</span>
                                            </button>
                                        </div>
                                        <textarea
                                            rows={4}
                                            value={postCaption}
                                            onChange={(e) => setPostCaption(e.target.value)}
                                            className="input-field w-full text-xs resize-none"
                                        />
                                    </div>
                                </div>

                                <a
                                    href={getApiUrl(result.video_url)}
                                    download={result.filename}
                                    className="btn-primary w-full py-2.5 flex items-center justify-center gap-2"
                                >
                                    <Download size={16} />
                                    <span>Download Final Ranking Video (MP4)</span>
                                </a>
                            </div>
                        ) : (
                            <>
                                {/* Header Title & Options */}
                                <div className="bg-paper2 border border-rule rounded-card p-4 space-y-3">
                                    <div className="flex items-center justify-between">
                                        <p className="eyebrow">1. Top Banner Title</p>
                                        <button
                                            type="button"
                                            onClick={handleReanalyze}
                                            disabled={isAnalyzing}
                                            className="text-xs text-brass hover:underline flex items-center gap-1 disabled:opacity-50"
                                        >
                                            {isAnalyzing ? <Loader2 size={12} className="animate-spin" /> : <Sparkles size={12} />}
                                            <span>{isAnalyzing ? 'Analyzing...' : 'Auto-Generate Title & Labels'}</span>
                                        </button>
                                    </div>
                                    <div className="grid grid-cols-2 gap-2 text-xs">
                                        <input
                                            className="input-field"
                                            value={title.line1_prefix}
                                            onChange={(e) => setTitle({ ...title, line1_prefix: e.target.value })}
                                            placeholder="Line 1 (e.g. Ranking )"
                                        />
                                        <input
                                            className="input-field text-red-400 font-semibold"
                                            value={title.line1_accent}
                                            onChange={(e) => setTitle({ ...title, line1_accent: e.target.value })}
                                            placeholder="Red Word (e.g. Funniest)"
                                        />
                                        <input
                                            className="input-field text-cyan-400 font-semibold"
                                            value={title.line2_accent}
                                            onChange={(e) => setTitle({ ...title, line2_accent: e.target.value })}
                                            placeholder="Cyan Word (e.g. Waterpark)"
                                        />
                                        <input
                                            className="input-field"
                                            value={title.line2_suffix}
                                            onChange={(e) => setTitle({ ...title, line2_suffix: e.target.value })}
                                            placeholder="Line 2 Suffix (e.g.  Fails)"
                                        />
                                    </div>
                                    <div className="flex flex-wrap items-center gap-3 pt-1 text-xs">
                                        <input
                                            className="input-field flex-1 min-w-[160px]"
                                            value={watermark}
                                            onChange={(e) => setWatermark(e.target.value)}
                                            placeholder="Optional channel watermark (e.g. @MyShorts)"
                                        />
                                        <label className="flex items-center gap-1.5 text-muted cursor-pointer">
                                            <input
                                                type="checkbox"
                                                checked={baitNumbering}
                                                onChange={(e) => setBaitNumbering(e.target.checked)}
                                                className="accent-brass"
                                            />
                                            <span>Viral swap (6 / 4)</span>
                                        </label>
                                    </div>
                                    <div className="flex items-center gap-2 pt-1 text-xs">
                                        <span className="text-muted shrink-0">Clip Transition SFX:</span>
                                        <SfxPicker
                                            value={transitionSfxId}
                                            options={sfxList}
                                            includeAuto
                                            onChange={setTransitionSfxId}
                                        />
                                        {transitionSfxId && transitionSfxId !== 'none' && transitionSfxId !== 'auto' && (
                                            <button
                                                type="button"
                                                onClick={() => playSfxPreview(transitionSfxId)}
                                                className="p-1.5 rounded border border-rule2 text-muted hover:text-brass"
                                                title="Replay transition SFX"
                                            >
                                                <Volume2 size={12} />
                                            </button>
                                        )}
                                    </div>
                                </div>

                                {/* Ranked Clips + SFX Editor */}
                                <div className="bg-paper2 border border-rule rounded-card p-4 space-y-3">
                                    <div className="flex items-center justify-between">
                                        <p className="eyebrow">2. Ranking Order (#1 Best → #{clips.length} Opener) &amp; SFX</p>
                                        <div>
                                            <input
                                                ref={sfxInputRef}
                                                type="file"
                                                accept="audio/*"
                                                className="hidden"
                                                onChange={(e) => handleUploadCustomSfx(e.target.files?.[0])}
                                            />
                                            <button
                                                type="button"
                                                onClick={() => sfxInputRef.current?.click()}
                                                disabled={isUploadingSfx}
                                                className="text-xs text-brass hover:underline flex items-center gap-1"
                                            >
                                                <Volume2 size={12} />
                                                <span>{isUploadingSfx ? 'Uploading...' : '+ Upload Custom SFX'}</span>
                                            </button>
                                        </div>
                                    </div>

                                    <div className="space-y-2">
                                        {clips.map((c, idx) => (
                                            <div
                                                key={`${c.filename}-${c.clip_index ?? idx}`}
                                                onClick={() => setSelectedIdx(idx)}
                                                className={`border rounded-input p-2.5 space-y-2 cursor-pointer transition-colors ${
                                                    selectedIdx === idx
                                                        ? 'bg-paper3/80 border-brass/70'
                                                        : 'bg-paper3/40 border-rule2 hover:border-rule'
                                                }`}
                                            >
                                                <div className="flex items-center gap-2">
                                                    <span className={`font-extrabold text-sm w-6 text-center ${RANK_TEXT_COLORS[c.rank] || 'text-ink'}`}>
                                                        #{displayRank(c.rank)}
                                                    </span>
                                                    <input
                                                        className="input-field flex-1 text-xs py-1"
                                                        value={c.label}
                                                        onChange={(e) => updateClip(idx, { label: e.target.value })}
                                                        placeholder="Short label + emoji"
                                                    />
                                                    <div className="flex gap-1">
                                                        <button
                                                            type="button"
                                                            onClick={() => moveClip(idx, -1)}
                                                            disabled={idx === 0}
                                                            className="p-1 rounded border border-rule2 text-muted hover:text-ink disabled:opacity-30"
                                                            title="Move rank up"
                                                        >
                                                            <ArrowUp size={12} />
                                                        </button>
                                                        <button
                                                            type="button"
                                                            onClick={() => moveClip(idx, 1)}
                                                            disabled={idx === clips.length - 1}
                                                            className="p-1 rounded border border-rule2 text-muted hover:text-ink disabled:opacity-30"
                                                            title="Move rank down"
                                                        >
                                                            <ArrowDown size={12} />
                                                        </button>
                                                    </div>
                                                </div>

                                                <div className="flex flex-wrap items-center gap-2 pl-8 text-[11px]">
                                                    <SfxPicker
                                                        value={c.sfx_id}
                                                        options={sfxList}
                                                        onChange={(val) => updateClip(idx, { sfx_id: val })}
                                                    />
                                                    {c.sfx_id && c.sfx_id !== 'none' && (
                                                        <button
                                                            type="button"
                                                            onClick={(e) => { e.stopPropagation(); playSfxPreview(c.sfx_id); }}
                                                            className="p-1 rounded border border-rule2 text-muted hover:text-brass"
                                                            title="Replay sound effect"
                                                        >
                                                            <Volume2 size={12} />
                                                        </button>
                                                    )}
                                                    <div className="flex flex-wrap items-center gap-1.5 text-muted" onClick={(e) => e.stopPropagation()}>
                                                        <span>Cut</span>
                                                        <button
                                                            type="button"
                                                            onClick={() => {
                                                                const ns = Math.max(0, (c.start_sec ?? 0) - 1);
                                                                updateClip(idx, { start_sec: ns });
                                                            }}
                                                            className="px-1.5 py-0.5 rounded border border-rule2 hover:border-brass text-[10px] font-mono text-ink"
                                                            title="Extend start 1s earlier"
                                                        >-1s</button>
                                                        <TimecodeInput
                                                            size="sm"
                                                            seconds={c.start_sec ?? 0}
                                                            onChange={(val) => {
                                                                const maxS = Math.max(0, (c.end_sec ?? c.duration ?? 60) - 1);
                                                                updateClip(idx, { start_sec: Math.min(maxS, Math.max(0, val)) });
                                                            }}
                                                        />
                                                        <button
                                                            type="button"
                                                            onClick={() => {
                                                                const maxS = Math.max(0, (c.end_sec ?? c.duration ?? 60) - 1);
                                                                updateClip(idx, { start_sec: Math.min(maxS, (c.start_sec ?? 0) + 1) });
                                                            }}
                                                            className="px-1.5 py-0.5 rounded border border-rule2 hover:border-brass text-[10px] font-mono text-ink"
                                                            title="Trim start 1s later"
                                                        >+1s</button>
                                                        <span>–</span>
                                                        <button
                                                            type="button"
                                                            onClick={() => {
                                                                const minE = (c.start_sec ?? 0) + 1;
                                                                updateClip(idx, { end_sec: Math.max(minE, (c.end_sec ?? c.duration ?? 5) - 1) });
                                                            }}
                                                            className="px-1.5 py-0.5 rounded border border-rule2 hover:border-brass text-[10px] font-mono text-ink"
                                                            title="Reduce end by 1s"
                                                        >-1s</button>
                                                        <TimecodeInput
                                                            size="sm"
                                                            seconds={c.end_sec ?? c.duration ?? 5}
                                                            onChange={(val) => {
                                                                const minE = (c.start_sec ?? 0) + 1;
                                                                const maxE = c.duration || 3600;
                                                                updateClip(idx, { end_sec: Math.max(minE, Math.min(maxE, val)) });
                                                            }}
                                                        />
                                                        <button
                                                            type="button"
                                                            onClick={() => {
                                                                const maxE = c.duration || 3600;
                                                                updateClip(idx, { end_sec: Math.min(maxE, (c.end_sec ?? c.duration ?? 5) + 1) });
                                                            }}
                                                            className="px-1.5 py-0.5 rounded border border-rule2 hover:border-brass text-[10px] font-mono text-ink"
                                                            title="Extend end by 1s"
                                                        >+1s</button>
                                                        <span className="font-mono text-[10px] text-brass ml-0.5">
                                                            ({Math.max(1, Math.round((c.end_sec ?? c.duration ?? 5) - (c.start_sec ?? 0)))}s)
                                                        </span>
                                                    </div>
                                                    <label className="flex items-center gap-1 text-muted">
                                                        <span>SFX at</span>
                                                        <input
                                                            type="number"
                                                            step="0.1"
                                                            min="0"
                                                            max={c.duration || 30}
                                                            value={c.impact_sec}
                                                            onChange={(e) => updateClip(idx, { impact_sec: parseFloat(e.target.value) || 0 })}
                                                            className="input-field w-14 py-1 text-xs text-center font-mono"
                                                        />
                                                        <span>s</span>
                                                    </label>
                                                </div>
                                            </div>
                                        ))}
                                    </div>

                                    <button
                                        onClick={handleRender}
                                        disabled={isRendering}
                                        className="btn-primary w-full py-2.5 mt-2 flex items-center justify-center gap-2"
                                    >
                                        {isRendering ? (
                                            <>
                                                <Loader2 size={16} className="animate-spin text-brassink" />
                                                <span>Rendering 9:16 Ranking Video...</span>
                                            </>
                                        ) : (
                                            <>
                                                <Sparkles size={16} />
                                                <span>Render Final Ranking Video</span>
                                            </>
                                        )}
                                    </button>
                                </div>
                            </>
                        )}
                    </div>
                </div>
            )}
            </div>
        </div>
    );
}
