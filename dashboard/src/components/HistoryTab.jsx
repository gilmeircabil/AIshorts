import React, { useState, useEffect, useMemo } from 'react';
import { Loader2, Download, Film, FolderOpen, Trash2 } from 'lucide-react';
import { apiFetch, apiJson } from '../lib/api';

// The signed-in user's saved video library (stored in R2) or self-hosted local jobs on disk.
export default function HistoryTab({ onReopenProject }) {
  const [videos, setVideos] = useState(null);
  const [localJobs, setLocalJobs] = useState(null);
  const [projects, setProjects] = useState({});
  const [reopening, setReopening] = useState(null);
  const [reopenError, setReopenError] = useState('');
  const [error, setError] = useState('');

  const loadLocal = () => {
    apiJson('/api/local-jobs')
      .then((d) => setLocalJobs(d.jobs || []))
      .catch(() => setError('Could not load local jobs.'));
  };

  useEffect(() => {
    loadLocal();
    apiJson('/api/history')
      .then((d) => setVideos(d.videos || []))
      .catch(() => setVideos([]));
    apiJson('/api/projects')
      .then((d) => {
        const map = {};
        for (const p of d.projects || []) map[p.job_id] = p;
        setProjects(map);
      })
      .catch(() => {});
  }, []);

  const groups = useMemo(() => {
    const byJob = new Map();
    for (const v of videos || []) {
      const key = v.job_id || v.id;
      if (!byJob.has(key)) byJob.set(key, []);
      byJob.get(key).push(v);
    }
    return [...byJob.entries()];
  }, [videos]);

  const handleReopen = async (jobId) => {
    if (!onReopenProject || reopening) return;
    setReopening(jobId);
    setReopenError('');
    try {
      await onReopenProject(jobId);
    } catch {
      setReopenError('Could not reopen this project. Please try again.');
      setReopening(null);
    }
  };

  const handleDeleteOne = async (jobId) => {
    if (!window.confirm('Delete this project and its clips permanently?')) return;
    await apiFetch(`/api/jobs/${jobId}`, { method: 'DELETE' });
    loadLocal();
  };

  const handleClearAll = async () => {
    if (!window.confirm('Delete ALL finished clips and free disk space?')) return;
    await apiFetch('/api/jobs', { method: 'DELETE' });
    loadLocal();
  };

  const fmtDate = (v) => {
    if (!v) return '';
    const d = typeof v === 'number' ? new Date(v * 1000) : new Date(v);
    return d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
  };

  if (videos === null && localJobs === null && !error) {
    return <div className="flex justify-center py-20"><Loader2 className="animate-spin text-brass" /></div>;
  }

  const hasCloud = groups.length > 0;
  const hasLocal = (localJobs || []).length > 0;
  const totalMb = (localJobs || []).reduce((acc, j) => acc + (j.size_mb || 0), 0).toFixed(1);

  return (
    <div className="h-full overflow-y-auto p-8 max-w-5xl mx-auto animate-fade">
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <p className="eyebrow mb-1.5">07 · HISTORY</p>
          <h1 className="font-display lowercase text-2xl text-ink mb-1">Your library</h1>
          <p className="text-muted text-sm lowercase">
            {hasLocal ? `${localJobs.length} local project(s) using ${totalMb} MB on disk.` : 'Reopen a past project or clear disk storage.'}
          </p>
        </div>
        {hasLocal && (
          <button onClick={handleClearAll} className="btn-ghost px-3 py-2 text-xs flex items-center gap-1.5">
            <Trash2 size={14} /> Clear All Clips
          </button>
        )}
      </div>

      {error && <p className="text-danger text-sm">{error}</p>}
      {reopenError && <p className="text-danger text-sm mb-4">{reopenError}</p>}

      {!hasCloud && !hasLocal && (
        <div className="text-center py-20 text-muted">
          <Film size={40} className="mx-auto mb-4 text-muted" />
          <p className="lowercase">No videos on disk. Generate your first short from the Clip Generator.</p>
        </div>
      )}

      {hasLocal && !hasCloud && (
        <div className="space-y-3">
          {localJobs.map((j) => (
            <div key={j.job_id} className="card p-4 flex flex-wrap items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="text-sm text-ink font-medium truncate">{j.title}</p>
                <p className="readout mt-0.5">
                  {fmtDate(j.created_at)} · {j.clip_count} clip{j.clip_count === 1 ? '' : 's'} · {j.size_mb} MB
                </p>
              </div>
              <div className="flex items-center gap-2">
                {onReopenProject && (
                  <button
                    onClick={() => handleReopen(j.job_id)}
                    disabled={!!reopening}
                    className="btn-ghost px-3 py-1.5 text-xs flex items-center gap-1.5"
                  >
                    {reopening === j.job_id ? <Loader2 size={14} className="animate-spin" /> : <FolderOpen size={14} />}
                    reopen
                  </button>
                )}
                {!j.active && (
                  <button
                    onClick={() => handleDeleteOne(j.job_id)}
                    className="btn-quiet px-2.5 py-1.5 text-xs flex items-center gap-1"
                    title="Delete project"
                  >
                    <Trash2 size={14} />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="space-y-10">
        {groups.map(([jobId, vids]) => {
          const project = projects[jobId];
          return (
            <section key={jobId}>
              <div className="flex flex-wrap items-center justify-between gap-3 mb-4 pb-2 border-b border-rule">
                <div className="min-w-0">
                  <p className="text-sm text-ink font-medium truncate" title={project?.title || vids[0]?.title}>
                    {project?.title || vids[0]?.title || 'Project'}
                  </p>
                  <p className="readout mt-0.5">
                    {fmtDate(vids[0]?.created_at)} · {vids.length} clip{vids.length === 1 ? '' : 's'}
                  </p>
                </div>
                {project && onReopenProject && (
                  <button
                    onClick={() => handleReopen(jobId)}
                    disabled={!!reopening}
                    className="btn-ghost px-3 py-2 text-xs shrink-0"
                  >
                    {reopening === jobId
                      ? <><Loader2 size={14} className="animate-spin" /> reopening…</>
                      : <><FolderOpen size={14} /> reopen project</>}
                  </button>
                )}
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-5">
                {vids.map((v) => (
                  <div key={v.id} className="card card-hover overflow-hidden group">
                    <div className="aspect-[9/16] bg-black">
                      <video src={v.view_url} controls preload="metadata" className="w-full h-full object-contain" />
                    </div>
                    <div className="p-3">
                      <p className="text-sm text-ink font-medium line-clamp-2 mb-1" title={v.title}>{v.title || 'Short'}</p>
                      <div className="flex items-center justify-between">
                        <span className="readout">{fmtDate(v.created_at)}</span>
                        <a href={v.download_url} className="text-micro font-mono uppercase text-brass hover:text-ink flex items-center gap-1 transition-colors" title="Download">
                          <Download size={14} /> Download
                        </a>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
}
