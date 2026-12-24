import React, { useEffect, useState } from 'react';
import { CheckCircle2, Clock, ShieldCheck, AlertCircle, Lock, FolderKanban, Receipt, LifeBuoy } from 'lucide-react';
import api from '../../services/api';
import { extractErrorMessage } from '../../utils/errors';
import { useAuthStore } from '../../stores/authStore';

const PORTAL_ROLES = ['Client', 'Founder', 'Super Admin', 'Branch Manager', 'Project Manager', 'Sales Manager'];

export const ClientPortalPage: React.FC = () => {
  const user = useAuthStore((state) => state.user);
  const canAccessPortal = Boolean(user?.roles?.some((r) => PORTAL_ROLES.includes(r)));
  const [activeTab, setActiveTab] = useState<'projects' | 'invoices' | 'tickets'>('projects');
  const [projects, setProjects] = useState<any[]>([]);
  const [invoices, setInvoices] = useState<any[]>([]);
  const [tickets, setTickets] = useState<any[]>([]);
  const [ticketForm, setTicketForm] = useState({ subject: '', description: '', priority: 'Medium' });
  const [tasksByProj, setTasksByProj] = useState<Record<string, any[]>>({});
  const [revisionComment, setRevisionComment] = useState<Record<string, string>>({});
  const [submittingId, setSubmittingId] = useState<string | null>(null);
  const [banner, setBanner] = useState<{ type: 'success' | 'error'; msg: string } | null>(null);
  const [loading, setLoading] = useState(true);

  const toArray = (v: any): any[] =>
    Array.isArray(v) ? v : Array.isArray(v?.items) ? v.items : Array.isArray(v?.data) ? v.data : [];

  const loadPortalData = async () => {
    setLoading(true);
    try {
      const projRes = await api.get<any>('/projects');
      const list = toArray(projRes.data);
      setProjects(list);
      const taskMap: Record<string, any[]> = {};
      await Promise.all(
        list.slice(0, 5).map(async (p) => {
          const tRes = await api.get<any>(`/projects/${p.id}/tasks`).catch(() => ({ data: [] }));
          taskMap[p.id] = toArray(tRes.data);
        })
      );
      setTasksByProj(taskMap);
      const [invRes, tickRes] = await Promise.all([
        api.get<any>('/finance/portal/my-invoices').catch(() => ({ data: [] })),
        api.get<any>('/support/tickets').catch(() => ({ data: [] })),
      ]);
      setInvoices(toArray(invRes.data));
      setTickets(toArray(tickRes.data));
    } catch (err: any) {
      setBanner({ type: 'error', msg: extractErrorMessage(err, 'Failed to load client portal') });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (canAccessPortal) {
      loadPortalData();
    } else {
      setLoading(false);
    }
  }, [canAccessPortal]);

  if (!canAccessPortal) {
    return (
      <div className="bg-white border border-border rounded-xl p-8 text-center space-y-3 shadow-xs max-w-lg mx-auto mt-8">
        <div className="w-12 h-12 rounded-full bg-surface-secondary flex items-center justify-center mx-auto text-text-muted">
          <Lock className="w-6 h-6" />
        </div>
        <h1 className="text-lg font-bold text-navy">Client Portal Access Restricted</h1>
        <p className="text-xs text-text-muted">
          This workspace is restricted to Client accounts and Project/Account Management roles.
        </p>
      </div>
    );
  }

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

      {/* KPI Summary & Tab Navigation */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <button
          type="button"
          onClick={() => setActiveTab('projects')}
          className={`text-left p-4 rounded-xl border transition-all flex items-center justify-between ${
            activeTab === 'projects' ? 'bg-primary/5 border-primary shadow-xs' : 'bg-white border-border hover:border-primary/40'
          }`}
        >
          <div>
            <p className="text-[11px] font-semibold text-text-muted uppercase tracking-wider">Projects</p>
            <p className="text-2xl font-bold text-navy mt-0.5">{projects.length}</p>
          </div>
          <FolderKanban className={`w-6 h-6 ${activeTab === 'projects' ? 'text-primary' : 'text-text-subtle'}`} />
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('invoices')}
          className={`text-left p-4 rounded-xl border transition-all flex items-center justify-between ${
            activeTab === 'invoices' ? 'bg-primary/5 border-primary shadow-xs' : 'bg-white border-border hover:border-primary/40'
          }`}
        >
          <div>
            <p className="text-[11px] font-semibold text-text-muted uppercase tracking-wider">Invoices</p>
            <p className="text-2xl font-bold text-navy mt-0.5">{invoices.length}</p>
          </div>
          <Receipt className={`w-6 h-6 ${activeTab === 'invoices' ? 'text-primary' : 'text-text-subtle'}`} />
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('tickets')}
          className={`text-left p-4 rounded-xl border transition-all flex items-center justify-between ${
            activeTab === 'tickets' ? 'bg-primary/5 border-primary shadow-xs' : 'bg-white border-border hover:border-primary/40'
          }`}
        >
          <div>
            <p className="text-[11px] font-semibold text-text-muted uppercase tracking-wider">Support Tickets</p>
            <p className="text-2xl font-bold text-navy mt-0.5">{tickets.length}</p>
          </div>
          <LifeBuoy className={`w-6 h-6 ${activeTab === 'tickets' ? 'text-primary' : 'text-text-subtle'}`} />
        </button>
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
      ) : activeTab === 'projects' && (
        projects.length === 0 ? (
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
        )
      )}

      {!loading && activeTab === 'invoices' && (
        <div className="space-y-4">
          {/* Client Finance Summary (PDF 2 Section 32) */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="bg-white border border-border rounded-xl p-3.5">
              <p className="text-[11px] font-semibold text-text-muted uppercase">Total Invoiced</p>
              <p className="text-lg font-bold text-navy mt-0.5">
                ₹{invoices.reduce((s, i) => s + Number(i.total_amount ?? 0), 0).toLocaleString('en-IN')}
              </p>
            </div>
            <div className="bg-white border border-border rounded-xl p-3.5">
              <p className="text-[11px] font-semibold text-text-muted uppercase">Amount Paid</p>
              <p className="text-lg font-bold text-emerald-600 mt-0.5">
                ₹{invoices.reduce((s, i) => s + Number(i.paid_amount ?? 0), 0).toLocaleString('en-IN')}
              </p>
            </div>
            <div className="bg-white border border-border rounded-xl p-3.5">
              <p className="text-[11px] font-semibold text-text-muted uppercase">Pending Balance</p>
              <p className="text-lg font-bold text-amber-600 mt-0.5">
                ₹{invoices.reduce((s, i) => s + Number(i.balance_due ?? (i.status === 'PAID' ? 0 : i.total_amount ?? 0)), 0).toLocaleString('en-IN')}
              </p>
            </div>
            <div className="bg-white border border-border rounded-xl p-3.5">
              <p className="text-[11px] font-semibold text-text-muted uppercase">UPI / Bank Transfer</p>
              <p className="text-xs font-semibold text-primary mt-1">humeen@icici · NEFT/IMPS</p>
            </div>
          </div>

          <div className="bg-white border border-border rounded-xl p-4 space-y-2">
            <h3 className="text-sm font-bold text-navy">Client Invoices & Payment Proof</h3>
            {invoices.length === 0 ? (
              <p className="text-xs text-text-muted py-4 text-center">No invoices found.</p>
            ) : (
              invoices.map((inv) => (
                <div key={inv.id} className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3 border border-border rounded-lg text-xs">
                  <div>
                    <span className="font-semibold text-navy">{inv.invoice_number || inv.id.slice(0, 8)}</span>{' '}
                    <span className="text-text-muted">· ₹{Number(inv.total_amount ?? 0).toLocaleString('en-IN')} · {inv.status}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <button
                      type="button"
                      onClick={() => {
                        const input = document.createElement('input');
                        input.type = 'file';
                        input.accept = '.png,.jpg,.jpeg,.pdf';
                        input.onchange = async () => {
                          const file = input.files?.[0];
                          if (!file) return;
                          const utr = window.prompt(`Enter UTR / Payment Reference for ${inv.invoice_number || inv.id.slice(0, 8)}:`);
                          if (!utr) return;
                          const fd = new FormData();
                          fd.append('amount', String(Number(inv.balance_due ?? inv.total_amount ?? 0) || 1));
                          fd.append('utr', utr);
                          fd.append('method', 'UPI');
                          fd.append('payment_date', new Date().toISOString().slice(0, 10));
                          fd.append('file', file);
                          try {
                            await api.post(`/finance/portal/my-invoices/${inv.id}/payment-proof`, fd, {
                              headers: { 'Content-Type': 'multipart/form-data' },
                            });
                            setBanner({ type: 'success', msg: `Payment proof file (${file.name}, UTR: ${utr}) uploaded for Finance verification.` });
                          } catch (err: any) {
                            setBanner({ type: 'error', msg: extractErrorMessage(err, 'Failed to upload payment proof') });
                          }
                        };
                        input.click();
                      }}
                      className="px-2.5 py-1 bg-surface-secondary hover:bg-border/50 text-navy rounded-lg font-semibold"
                    >
                      Submit Payment Proof
                    </button>
                    <button
                      type="button"
                      onClick={async () => {
                        const res = await api.get(`/finance/portal/my-invoices/${inv.id}/pdf`, { responseType: 'blob' });
                        const url = URL.createObjectURL(res.data);
                        window.open(url, '_blank');
                      }}
                      className="text-primary font-semibold hover:underline"
                    >
                      Download PDF
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {!loading && activeTab === 'tickets' && (
        <div className="bg-white border border-border rounded-xl p-4 space-y-4">
          <h3 className="text-sm font-bold text-navy">Support Tickets</h3>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (!ticketForm.subject.trim()) return;
              await api.post('/support/tickets', ticketForm);
              setTicketForm({ subject: '', description: '', priority: 'Medium' });
              const tickRes = await api.get<any[]>('/support/tickets').catch(() => ({ data: [] }));
              setTickets(tickRes.data || []);
              setBanner({ type: 'success', msg: 'Support ticket submitted.' });
            }}
            className="grid grid-cols-1 md:grid-cols-4 gap-2"
          >
            <input placeholder="Subject" value={ticketForm.subject} onChange={(e) => setTicketForm({ ...ticketForm, subject: e.target.value })} className="px-2.5 py-1.5 text-xs border border-border rounded-lg" required />
            <input placeholder="Description" value={ticketForm.description} onChange={(e) => setTicketForm({ ...ticketForm, description: e.target.value })} className="px-2.5 py-1.5 text-xs border border-border rounded-lg" />
            <select value={ticketForm.priority} onChange={(e) => setTicketForm({ ...ticketForm, priority: e.target.value })} className="px-2.5 py-1.5 text-xs border border-border rounded-lg bg-white">
              <option value="Low">Low</option>
              <option value="Medium">Medium</option>
              <option value="High">High</option>
            </select>
            <button type="submit" className="px-3 py-1.5 bg-primary text-white text-xs font-semibold rounded-lg">Submit Ticket</button>
          </form>
          <div className="space-y-2">
            {tickets.length === 0 ? (
              <p className="text-xs text-text-muted py-4 text-center">No support tickets yet.</p>
            ) : (
              tickets.map((tk) => (
                <div key={tk.id} className="flex items-center justify-between p-2.5 border border-border rounded-lg text-xs">
                  <div>
                    <span className="font-semibold text-navy">{tk.subject}</span>{' '}
                    <span className="text-text-muted">· {tk.priority} · {tk.status}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};
