import React, { useEffect, useState } from 'react';
import api from '../../services/api';
import { useAuthStore } from '../../stores/authStore';
import { ClipboardCheck, Plus, CheckCircle2, MessageSquare } from 'lucide-react';
import { extractErrorMessage } from '../../utils/errors';

interface WorkReport {
  id: string;
  employee_id: string;
  report_date: string;
  completed_tasks: string;
  wip_tasks?: string;
  blockers?: string;
  hours_worked: number;
  tomorrows_plan?: string;
  manager_status: string;
  manager_comment?: string;
}

export const WorkReportsPage: React.FC = () => {
  const { user, activeBranchId } = useAuthStore();
  const [reports, setReports] = useState<WorkReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [showSubmit, setShowSubmit] = useState(false);

  const [form, setForm] = useState({
    completed_tasks: '',
    wip_tasks: '',
    blockers: '',
    hours_worked: '8',
    tomorrows_plan: '',
  });

  const isManager = user?.roles.some((r) => ['Founder', 'Super Admin', 'Project Manager', 'Team Lead', 'Branch Manager'].includes(r));

  const loadReports = async () => {
    setLoading(true);
    try {
      const res = await api.get<WorkReport[]>('/work-reports');
      setReports(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReports();
  }, [activeBranchId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/work-reports', {
        ...form,
        hours_worked: parseFloat(form.hours_worked) || 0,
      });
      setShowSubmit(false);
      setForm({ completed_tasks: '', wip_tasks: '', blockers: '', hours_worked: '8', tomorrows_plan: '' });
      loadReports();
    } catch (err: any) {
      alert(extractErrorMessage(err, 'Failed to submit report'));
    }
  };

  const handleReview = async (reportId: string, status: 'Reviewed' | 'Needs Update') => {
    const comment = prompt(`Enter manager comment (${status}):`, status === 'Reviewed' ? 'Good progress' : 'Please clarify blockers');
    if (comment === null) return;
    try {
      await api.patch(`/work-reports/${reportId}/review`, {
        manager_status: status,
        manager_comment: comment,
      });
      loadReports();
    } catch (err: any) {
      alert(extractErrorMessage(err, 'Review failed'));
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white border border-border rounded-xl p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-xs">
        <div>
          <h1 className="text-xl font-bold text-navy flex items-center space-x-2">
            <ClipboardCheck className="w-5 h-5 text-primary" />
            <span>Daily Work Reports (DWR)</span>
          </h1>
          <p className="text-xs text-text-muted mt-1">
            Track daily accomplishments, blockers, hours worked, and manager reviews.
          </p>
        </div>

        <button
          onClick={() => setShowSubmit(true)}
          className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-xs font-semibold shadow-xs"
        >
          <Plus className="w-4 h-4" />
          <span>Submit Today's Report</span>
        </button>
      </div>

      {loading ? (
        <div className="p-8 text-center text-xs text-text-muted">Loading work reports...</div>
      ) : reports.length === 0 ? (
        <div className="bg-white border border-border rounded-xl p-10 text-center text-xs text-text-muted">
          No daily work reports submitted yet.
        </div>
      ) : (
        <div className="space-y-4">
          {reports.map((r) => (
            <div key={r.id} className="bg-white border border-border rounded-xl p-5 shadow-xs space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3">
                  <span className="font-mono font-bold text-xs text-primary bg-blue-50 px-2.5 py-1 rounded">
                    {r.report_date}
                  </span>
                  <span className="text-xs font-semibold text-text-main">{r.hours_worked} Hours Logged</span>
                </div>
                <span className={`text-[10px] font-semibold px-2.5 py-1 rounded-full ${
                  r.manager_status === 'Reviewed' ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-700'
                }`}>
                  {r.manager_status}
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs pt-2 border-t border-border">
                <div>
                  <span className="font-semibold text-navy block mb-1">Completed Tasks</span>
                  <p className="text-text-muted whitespace-pre-line">{r.completed_tasks}</p>
                </div>
                <div>
                  <span className="font-semibold text-navy block mb-1">Work in Progress & Tomorrow's Plan</span>
                  <p className="text-text-muted">{r.wip_tasks || '-'}</p>
                  {r.tomorrows_plan && <p className="text-text-muted mt-1">Next: {r.tomorrows_plan}</p>}
                </div>
              </div>

              {r.blockers && (
                <div className="text-xs bg-red-50 border border-red-100 p-2.5 rounded-lg text-red-700">
                  <span className="font-semibold">Blockers:</span> {r.blockers}
                </div>
              )}

              {r.manager_comment && (
                <div className="text-xs bg-surface-secondary border border-border p-2.5 rounded-lg flex items-center space-x-2">
                  <MessageSquare className="w-3.5 h-3.5 text-primary" />
                  <span><strong>Manager Review:</strong> {r.manager_comment}</span>
                </div>
              )}

              {isManager && r.manager_status !== 'Reviewed' && (
                <div className="flex justify-end space-x-2 pt-2">
                  <button
                    onClick={() => handleReview(r.id, 'Reviewed')}
                    className="inline-flex items-center space-x-1 px-3 py-1.5 bg-emerald-600 text-white rounded-lg text-xs font-semibold"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    <span>Approve / Mark Reviewed</span>
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {showSubmit && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl border border-border max-w-lg w-full p-6 shadow-lg">
            <h2 className="text-base font-bold text-navy mb-4">Submit Daily Work Report</h2>
            <form onSubmit={handleSubmit} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold mb-1">Completed Tasks *</label>
                <textarea
                  required
                  rows={3}
                  value={form.completed_tasks}
                  onChange={(e) => setForm({ ...form, completed_tasks: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold mb-1">Hours Worked</label>
                  <input
                    type="number"
                    step="0.5"
                    value={form.hours_worked}
                    onChange={(e) => setForm({ ...form, hours_worked: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg"
                  />
                </div>
                <div>
                  <label className="block font-semibold mb-1">Blockers</label>
                  <input
                    value={form.blockers}
                    onChange={(e) => setForm({ ...form, blockers: e.target.value })}
                    placeholder="None"
                    className="w-full px-3 py-2 border border-border rounded-lg"
                  />
                </div>
              </div>
              <div>
                <label className="block font-semibold mb-1">Work in Progress</label>
                <textarea
                  rows={2}
                  value={form.wip_tasks}
                  onChange={(e) => setForm({ ...form, wip_tasks: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">Tomorrow's Plan</label>
                <input
                  value={form.tomorrows_plan}
                  onChange={(e) => setForm({ ...form, tomorrows_plan: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg"
                />
              </div>
              <div className="flex justify-end space-x-2 pt-3">
                <button type="button" onClick={() => setShowSubmit(false)} className="px-4 py-2 border border-border rounded-lg">
                  Cancel
                </button>
                <button type="submit" className="px-4 py-2 bg-primary text-white rounded-lg font-semibold">
                  Submit Report
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
