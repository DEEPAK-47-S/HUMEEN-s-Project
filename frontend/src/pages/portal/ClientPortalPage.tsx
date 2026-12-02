import React, { useEffect, useState } from 'react';
import { CheckCircle2, Clock, ShieldCheck, AlertCircle } from 'lucide-react';
import api from '../../services/api';
import { extractErrorMessage } from '../../utils/errors';

export const ClientPortalPage: React.FC = () => {
  const [projects, setProjects] = useState<any[]>([]);
  const [tasksByProj, setTasksByProj] = useState<Record<string, any[]>>({});
  const [revisionComment, setRevisionComment] = useState<Record<string, string>>({});
  const [submittingId, setSubmittingId] = useState<string | null>(null);
  const [banner, setBanner] = useState<{ type: 'success' | 'error'; msg: string } | null>(null);
  const [loading, setLoading] = useState(true);

  const loadPortalData = async () => {
    setLoading(true);
    try {
      const projRes = await api.get<any[]>('/projects');
      const list = projRes.data || [];
      setProjects(list);
      const taskMap: Record<string, any[]> = {};
      await Promise.all(
        list.slice(0, 5).map(async (p) => {
          const tRes = await api.get<any[]>(`/projects/${p.id}/tasks`).catch(() => ({ data: [] }));
          taskMap[p.id] = tRes.data || [];
        })
      );
      setTasksByProj(taskMap);
    } catch (err: any) {
      setBanner({ type: 'error', msg: extractErrorMessage(err, 'Failed to load client portal') });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPortalData();
  }, []);

  const handleDecision = async (taskId: string, decision: 'approved' | 'revision_requested') => {
    if (submittingId) return;
    setSubmittingId(taskId);
    setBanner(null);
    try {
      await api.post(`/tasks/${taskId}/client-decision`, {
        decision,
        comment: decision === 'revision_requested' ? (revisionComment[taskId] || 'Revision requested') : '',
      });
      setBanner({
        type: 'success',
        msg: decision === 'approved' ? 'Deliverable approved.' : 'Revision request submitted.',
      });
      await loadPortalData();
    } catch (err: any) {
      setBanner({ type: 'error', msg: extractErrorMessage(err, 'Failed to submit decision') });
    } finally {
      setSubmittingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white border border-border rounded-xl p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs">
        <div>
          <h1 className="text-xl font-bold text-navy flex items-center space-x-2">
            <ShieldCheck className="w-5 h-5 text-primary" />
            <span>Client Portal — Projects, Deliverables & Approvals</span>
          </h1>
          <p className="text-xs text-text-muted mt-1">
            Isolated client-scoped workspace for reviewing deliverables, approving milestones, and requesting revisions.
          </p>
        </div>
      </div>

      {banner && (
        <div
          className={`p-3 rounded-lg text-xs font-semibold flex items-center space-x-2 border ${
            banner.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-red-50 border-red-200 text-red-700'
          }`}
        >
          {banner.type === 'success' ? <CheckCircle2 className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
          <span>{banner.msg}</span>
        </div>
      )}

      {loading ? (
        <div className="bg-white border border-border rounded-xl p-6 text-xs text-text-muted">Loading client projects...</div>
      ) : projects.length === 0 ? (
        <div className="bg-white border border-border rounded-xl p-6 text-xs text-text-muted">No projects assigned to this client account.</div>
      ) : (
        <div className="grid grid-cols-1 gap-5">
          {projects.map((p) => {
            const tasks = tasksByProj[p.id] || [];
            return (
              <div key={p.id} className="bg-white border border-border rounded-xl p-5 space-y-4 shadow-xs">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-sm font-bold text-navy">{p.name}</h2>
                    <span className="text-[11px] text-text-muted">Status: {p.status}</span>
                  </div>
                  <span className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-primary/10 text-primary">
                    {tasks.length} Deliverables / Tasks
                  </span>
                </div>

                {tasks.length > 0 && (
                  <div className="divide-y divide-border border-t border-border pt-2">
                    {tasks.map((t) => (
                      <div key={t.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
                        <div>
                          <div className="font-semibold text-navy">{t.title}</div>
                          <div className="text-[11px] text-text-muted flex items-center space-x-1 mt-0.5">
                            <Clock className="w-3 h-3" />
                            <span>Status: {t.status}</span>
                          </div>
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                          <input
                            type="text"
                            placeholder="Revision comment..."
                            value={revisionComment[t.id] || ''}
                            onChange={(e) => setRevisionComment((prev) => ({ ...prev, [t.id]: e.target.value }))}
                            className="px-2.5 py-1 border border-border rounded-lg text-xs"
                          />
                          <button
                            type="button"
                            disabled={submittingId === t.id}
                            onClick={() => handleDecision(t.id, 'approved')}
                            className="px-3 py-1.5 bg-emerald-600 text-white rounded-lg font-semibold disabled:opacity-50"
                          >
                            {submittingId === t.id ? 'Saving...' : 'Approve'}
                          </button>
                          <button
                            type="button"
                            disabled={submittingId === t.id}
                            onClick={() => handleDecision(t.id, 'revision_requested')}
                            className="px-3 py-1.5 bg-amber-600 text-white rounded-lg font-semibold disabled:opacity-50"
                          >
                            Request Revision
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
