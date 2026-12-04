import React, { useEffect, useState } from 'react';
import api from '../services/api';
import { useAuthStore } from '../stores/authStore';
import { ShieldCheck, KeyRound, Laptop, CheckCircle2 } from 'lucide-react';

interface SessionItem {
  id: string;
  ip_address: string | null;
  created_at: string | null;
  expires_at: string | null;
}

export const SettingsPage: React.FC = () => {
  const { user } = useAuthStore();
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const [sessions, setSessions] = useState<SessionItem[]>([]);

  useEffect(() => {
    api.get('/auth/sessions').then((res) => setSessions(res.data || [])).catch(() => {});
  }, []);

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFeedback(null);
    try {
      const res = await api.post('/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setFeedback({ type: 'ok', text: res.data.message || 'Password updated.' });
      setCurrentPassword('');
      setNewPassword('');
    } catch (err: any) {
      setFeedback({
        type: 'err',
        text: err?.response?.data?.detail || 'Failed to update password',
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-xl font-bold text-navy flex items-center space-x-2">
          <ShieldCheck className="w-5 h-5 text-primary" />
          <span>Account Security &amp; Session Settings</span>
        </h1>
        <p className="text-xs text-text-muted mt-1">
          Manage your password and inspect active authenticated sessions for {user?.email}.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <form onSubmit={handleChangePassword} className="bg-white border border-border rounded-xl p-5 shadow-xs space-y-4">
          <div className="flex items-center space-x-2 text-sm font-bold text-navy">
            <KeyRound className="w-4 h-4 text-primary" />
            <span>Change Password</span>
          </div>
          {feedback && (
            <div className={`p-3 rounded-lg text-xs font-semibold flex items-center space-x-2 ${feedback.type === 'ok' ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-red-50 text-red-700 border border-red-200'}`}>
              <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
              <span>{feedback.text}</span>
            </div>
          )}
          <div>
            <label className="block text-xs font-semibold text-text-main mb-1">Current Password</label>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-border rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-text-main mb-1">New Password (min 8 chars)</label>
            <input
              type="password"
              required
              minLength={8}
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full px-3 py-2 text-xs border border-border rounded-lg"
            />
          </div>
          <button
            type="submit"
            disabled={saving}
            className="px-4 py-2 rounded-lg bg-primary hover:bg-primary-hover text-white text-xs font-bold transition-colors disabled:opacity-50"
          >
            {saving ? 'Updating...' : 'Update Password'}
          </button>
        </form>

        <div className="bg-white border border-border rounded-xl p-5 shadow-xs space-y-3">
          <div className="flex items-center space-x-2 text-sm font-bold text-navy">
            <Laptop className="w-4 h-4 text-primary" />
            <span>Active Sessions ({sessions.length})</span>
          </div>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {sessions.length === 0 ? (
              <div className="text-xs text-text-muted py-4">No active refresh sessions recorded.</div>
            ) : (
              sessions.map((s) => (
                <div key={s.id} className="p-2.5 rounded-lg bg-surface-secondary border border-border/60 text-xs">
                  <div className="font-semibold text-navy">IP: {s.ip_address || 'Unknown'}</div>
                  <div className="text-[11px] text-text-muted">
                    Created: {s.created_at ? new Date(s.created_at).toLocaleString('en-IN') : '-'}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {user?.roles?.includes('Super Admin') && <SuperAdminDataFeedCard />}
    </div>
  );
};

const SuperAdminDataFeedCard: React.FC = () => {
  const [empCount, setEmpCount] = useState(120);
  const [months, setMonths] = useState(24);
  const [preview, setPreview] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const loadHistory = async () => {
    try {
      const res = await api.get('/data-feeding/batches');
      setHistory(res.data?.batches || []);
    } catch {
      setHistory([]);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handlePreview = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.post('/data-feeding/preview', { years: months >= 36 ? 5 : 2, branch_scope: 'BOTH' });
      setPreview(res.data);
    } finally {
      setBusy(false);
    }
  };

  const handleImport = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.post('/data-feeding/execute', { years: months >= 36 ? 5 : 2, branch_scope: 'BOTH', confirmed: true });
      setMsg(`Imported batch ${res.data.batch_id}: ${JSON.stringify(res.data.created_counts)}`);
      setPreview(null);
      loadHistory();
    } catch (err: any) {
      setMsg(err?.response?.data?.detail || 'Import failed');
    } finally {
      setBusy(false);
    }
  };

  const handleRollback = async (tag: string) => {
    setBusy(true);
    try {
      const res = await api.post(`/data-feeding/batches/${tag}/rollback`, {});
      setMsg(`Rolled back ${tag}: ${res.data.deleted} records deleted.`);
      loadHistory();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-border p-6 space-y-4">
      <div>
        <h2 className="text-sm font-bold text-navy">Super Admin Data Feed (Demo / Historical Generator)</h2>
        <p className="text-xs text-text-muted mt-0.5">Generate isolated DEMO-tagged employees (100–200) and up to 24 months of financial records with safe rollback.</p>
      </div>
      {msg && <div className="p-2.5 rounded-lg bg-blue-50 text-blue-800 text-xs font-medium">{msg}</div>}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end text-xs">
        <div>
          <label className="block font-semibold text-navy mb-1">Employees (100–200)</label>
          <input type="number" min={100} max={200} value={empCount} onChange={(e) => setEmpCount(Number(e.target.value))} className="w-full px-3 py-2 border border-border rounded-lg" />
        </div>
        <div>
          <label className="block font-semibold text-navy mb-1">Months (1–24)</label>
          <input type="number" min={1} max={24} value={months} onChange={(e) => setMonths(Number(e.target.value))} className="w-full px-3 py-2 border border-border rounded-lg" />
        </div>
        <button type="button" disabled={busy} onClick={handlePreview} className="px-4 py-2 rounded-lg border border-border font-semibold text-navy hover:bg-surface-secondary">
          Preview Dataset
        </button>
        <button type="button" disabled={busy} onClick={handleImport} className="px-4 py-2 rounded-lg bg-primary text-white font-semibold hover:bg-primary-hover">
          Run Safe Import
        </button>
      </div>
      {preview && (
        <div className="p-3 rounded-lg bg-slate-50 border border-border text-xs">
          Preview: {preview.valid ? 'Valid' : preview.errors?.join(', ')} — {preview.preview?.employees} employees, {preview.preview?.invoices} invoices, {preview.preview?.payments} payments.
        </div>
      )}
      {history.length > 0 && (
        <div className="space-y-1.5 text-xs">
          <div className="font-bold text-navy">Import & Rollback History</div>
          {history.map((h) => (
            <div key={h.batch_id || h.id} className="flex items-center justify-between p-2 rounded-lg bg-surface-secondary border border-border/60">
              <span><strong>{h.status || h.action}</strong> ({h.batch_id || h.batch_tag}) — {h.branch_scope} {h.years ? `${h.years}y` : h.details}</span>
              {(h.status === 'COMPLETED' || h.action === 'DATA_FEED_IMPORT') && (
                <button type="button" disabled={busy} onClick={() => handleRollback(h.batch_id || h.batch_tag)} className="text-red-600 font-semibold hover:underline">
                  Rollback
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
