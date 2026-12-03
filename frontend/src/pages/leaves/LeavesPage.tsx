import React, { useState, useEffect } from 'react';
import { 
  Calendar, 
  Plus, 
  CheckCircle, 
  XCircle, 
  Clock, 
  AlertCircle,
  FileText
} from 'lucide-react';
import api from '../../services/api';
import { useAuthStore } from '../../stores/authStore';
import { extractErrorMessage } from '../../utils/errors';

interface LeaveBalance {
  id: string;
  leave_type_name?: string;
  leave_type_code?: string;
  leave_type?: {
    id?: string;
    name?: string;
    code?: string;
    is_paid?: boolean;
  };
  allocated_days?: number;
  total_allocated?: number;
  used_days: number;
  pending_days: number;
  remaining_days: number;
}

interface LeaveApplication {
  id: string;
  employee_id: string;
  employee?: {
    user?: {
      first_name: string;
      last_name: string;
    };
    employee_code: string;
  };
  leave_type_name?: string;
  leave_type?: {
    name?: string;
    code?: string;
  };
  start_date: string;
  end_date: string;
  days_count: number;
  reason: string;
  status: string;
  applied_at: string;
}

export const LeavesPage: React.FC = () => {
  const { user } = useAuthStore();
  const isHR = Boolean(user?.roles?.includes('Founder') || user?.roles?.includes('HR Manager'));

  const [balances, setBalances] = useState<LeaveBalance[]>([]);
  const [applications, setApplications] = useState<LeaveApplication[]>([]);
  const [leaveTypes, setLeaveTypes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [applyModalOpen, setApplyModalOpen] = useState(false);
  const [message, setMessage] = useState<{ text: string; type: 'success' | 'error' } | null>(null);

  // Form State
  const [leaveTypeId, setLeaveTypeId] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [reason, setReason] = useState('');

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [balRes, appRes, typesRes] = await Promise.all([
        api.get('/leaves/balances').catch(() => ({ data: [] })),
        api.get('/leaves/applications').catch(() => ({ data: [] })),
        api.get('/leaves/types').catch(() => ({ data: [] }))
      ]);
      setBalances(balRes.data);
      setApplications(appRes.data);
      setLeaveTypes(typesRes.data);
      if (typesRes.data.length > 0) setLeaveTypeId(typesRes.data[0].id);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleApply = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setMessage(null);
      await api.post('/leaves/apply', {
        leave_type_id: leaveTypeId,
        start_date: startDate,
        end_date: endDate,
        reason
      });
      setMessage({ text: 'Leave application submitted successfully', type: 'success' });
      setApplyModalOpen(false);
      setReason('');
      fetchData();
    } catch (err: any) {
      setMessage({ text: extractErrorMessage(err, 'Failed to submit application'), type: 'error' });
    }
  };

  const handleAction = async (applicationId: string, statusAction: 'APPROVED' | 'REJECTED') => {
    try {
      setMessage(null);
      await api.post(`/leaves/applications/${applicationId}/action`, {
        action: statusAction === 'APPROVED' ? 'Approved' : 'Rejected',
        comments: `Reviewed by ${user?.email || 'HR'}`
      });
      setMessage({ text: `Leave application ${statusAction.toLowerCase()}`, type: 'success' });
      fetchData();
    } catch (err: any) {
      setMessage({ text: extractErrorMessage(err, 'Failed to update leave'), type: 'error' });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy">Leave Management</h1>
          <p className="text-text-muted text-sm mt-1">
            Track leave balances, apply for leaves, and review approvals.
          </p>
        </div>
        <button
          onClick={() => setApplyModalOpen(true)}
          className="inline-flex items-center space-x-2 px-4 py-2 bg-primary hover:bg-primary-hover text-white text-sm font-medium rounded-lg shadow-xs transition-colors"
        >
          <Plus className="w-4 h-4" />
          <span>Apply Leave</span>
        </button>
      </div>

      {message && (
        <div className={`p-4 rounded-xl border text-sm flex items-center space-x-2 ${
          message.type === 'success' ? 'bg-green-50 border-green-200 text-green-800' : 'bg-red-50 border-red-200 text-red-800'
        }`}>
          {message.type === 'success' ? <CheckCircle className="w-4 h-4" /> : <AlertCircle className="w-4 h-4" />}
          <span>{message.text}</span>
        </div>
      )}

      {/* Balance Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
        {balances.map((b) => {
          const matchedType = leaveTypes.find((lt) => lt.id === (b as any).leave_type_id);
          const typeName = b.leave_type?.name || b.leave_type_name || matchedType?.name || b.leave_type_code || 'Leave Type';
          const isPaid = b.leave_type?.is_paid ?? matchedType?.is_paid ?? true;
          const remaining = Math.max(0, Number(b.remaining_days) || 0);
          const used = Math.max(0, Number(b.used_days) || 0);
          const total = Math.max(0, Number(b.total_allocated ?? b.allocated_days ?? (remaining + used)) || 0);
          const usedPct = total > 0 ? Math.min(100, Math.max(0, Math.round((used / total) * 100))) : 0;
          return (
          <div key={b.id} className="bg-white p-5 rounded-2xl border border-border shadow-xs">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase text-text-muted">
                {typeName}
              </span>
              <span className={`text-[11px] font-medium px-2 py-0.5 rounded-full ${isPaid ? 'bg-blue-50 text-primary' : 'bg-slate-100 text-slate-700'}`}>
                {isPaid ? 'Paid' : 'Unpaid'}
              </span>
            </div>
            <div className="mt-3 flex items-baseline justify-between">
              <div>
                <span className="text-3xl font-extrabold text-navy">{remaining.toFixed(1)}</span>
                <span className="text-xs text-text-muted ml-1">days left</span>
              </div>
              <span className="text-xs text-text-subtle">{used.toFixed(1)} used</span>
            </div>
            <div className="mt-3 w-full bg-slate-100 rounded-full h-1.5 overflow-hidden">
              <div 
                className="bg-primary h-1.5 rounded-full transition-all" 
                style={{ width: `${usedPct}%` }}
              />
            </div>
          </div>
          );
        })}
      </div>

      {/* Leave Applications History */}
      <div className="bg-white rounded-2xl border border-border shadow-xs overflow-hidden">
        <div className="px-6 py-4 border-b border-border flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <FileText className="w-5 h-5 text-primary" />
            <h2 className="text-base font-semibold text-navy">Leave Requests</h2>
          </div>
          <span className="text-xs text-text-muted">History & approvals</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-surface-secondary text-text-muted text-xs uppercase font-medium border-b border-border">
              <tr>
                <th className="px-6 py-3">Employee</th>
                <th className="px-6 py-3">Type</th>
                <th className="px-6 py-3">Period</th>
                <th className="px-6 py-3">Days</th>
                <th className="px-6 py-3">Reason</th>
                <th className="px-6 py-3">Status</th>
                {isHR && <th className="px-6 py-3 text-right">Actions</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-6 py-8 text-center text-text-muted">Loading requests...</td>
                </tr>
              ) : applications.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-6 py-8 text-center text-text-muted">No leave requests found.</td>
                </tr>
              ) : (
                applications.map((app) => (
                  <tr key={app.id} className="hover:bg-slate-50 transition-colors">
                    <td className="px-6 py-3.5">
                      <div className="font-medium text-navy">
                        {app.employee?.user ? `${app.employee.user.first_name} ${app.employee.user.last_name}` : 'Self'}
                      </div>
                      <div className="text-xs text-text-subtle">{app.employee?.employee_code || user?.email}</div>
                    </td>
                    <td className="px-6 py-3.5 font-medium text-text-main">{app.leave_type?.name || app.leave_type_name || 'Leave'}</td>
                    <td className="px-6 py-3.5 text-text-muted">
                      {app.start_date} to {app.end_date}
                    </td>
                    <td className="px-6 py-3.5 font-semibold text-navy">{app.days_count}</td>
                    <td className="px-6 py-3.5 text-text-muted max-w-xs truncate">{app.reason}</td>
                    <td className="px-6 py-3.5">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                        app.status === 'APPROVED' ? 'bg-green-100 text-green-800' :
                        app.status === 'REJECTED' ? 'bg-red-100 text-red-800' :
                        'bg-amber-100 text-amber-800'
                      }`}>
                        {app.status}
                      </span>
                    </td>
                    {isHR && (
                      <td className="px-6 py-3.5 text-right">
                        {app.status === 'PENDING' && (
                          <div className="flex items-center justify-end space-x-2">
                            <button
                              onClick={() => handleAction(app.id, 'APPROVED')}
                              className="p-1.5 text-green-600 hover:bg-green-50 rounded-lg transition-colors"
                              title="Approve Leave"
                            >
                              <CheckCircle className="w-5 h-5" />
                            </button>
                            <button
                              onClick={() => handleAction(app.id, 'REJECTED')}
                              className="p-1.5 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                              title="Reject Leave"
                            >
                              <XCircle className="w-5 h-5" />
                            </button>
                          </div>
                        )}
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Apply Leave Modal */}
      {applyModalOpen && (
        <div className="fixed inset-0 bg-black/40 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-border">
            <h3 className="text-lg font-bold text-navy mb-2">Apply for Leave</h3>
            <p className="text-xs text-text-muted mb-4">
              Submit your dates and reason for supervisor review.
            </p>

            <form onSubmit={handleApply} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-text-main mb-1">Leave Type</label>
                <select
                  required
                  value={leaveTypeId}
                  onChange={(e) => setLeaveTypeId(e.target.value)}
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm bg-white"
                >
                  {leaveTypes.map((t) => (
                    <option key={t.id} value={t.id}>{t.name} ({t.code})</option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-text-main mb-1">Start Date</label>
                  <input
                    type="date"
                    required
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                    className="w-full px-3 py-2 border border-border rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-text-main mb-1">End Date</label>
                  <input
                    type="date"
                    required
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                    className="w-full px-3 py-2 border border-border rounded-lg text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-text-main mb-1">Reason</label>
                <textarea
                  required
                  rows={3}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="State the purpose of your leave..."
                  className="w-full px-3 py-2 border border-border rounded-lg text-sm"
                />
              </div>

              <div className="flex justify-end space-x-2 pt-2">
                <button
                  type="button"
                  onClick={() => setApplyModalOpen(false)}
                  className="px-4 py-2 border border-border text-sm font-medium rounded-lg hover:bg-surface-secondary text-text-muted"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-primary text-white text-sm font-medium rounded-lg hover:bg-primary-hover shadow-xs"
                >
                  Submit Application
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
