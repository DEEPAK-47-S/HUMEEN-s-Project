import React, { useState, useEffect, useCallback } from 'react';
import {
  LifeBuoy,
  Plus,
  Clock,
  CheckCircle2,
  AlertTriangle,
  MessageSquare,
  Filter,
  Search,
  X,
  Loader2,
  Send,
  RefreshCw,
  UserCheck,
  ChevronRight
} from 'lucide-react';
import api from '../../services/api';
import { useAuthStore } from '../../stores/authStore';

interface TicketComment {
  id: string;
  ticket_id: string;
  user_id?: string | null;
  is_internal: boolean;
  message: string;
  created_at: string;
}

interface SupportTicket {
  id: string;
  company_id: string;
  branch_id?: string | null;
  client_id?: string | null;
  ticket_number: string;
  title: string;
  description?: string | null;
  category: string;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  status: 'OPEN' | 'IN_PROGRESS' | 'WAITING_CLIENT' | 'RESOLVED' | 'CLOSED';
  contact_name?: string | null;
  contact_email?: string | null;
  assigned_to?: string | null;
  sla_due_date?: string | null;
  resolved_at?: string | null;
  resolution_notes?: string | null;
  created_by?: string | null;
  created_at: string;
  updated_at: string;
  comments: TicketComment[];
}

interface SupportSummary {
  total_tickets: number;
  open_tickets: number;
  in_progress_tickets: number;
  resolved_tickets: number;
  critical_sla_count: number;
}

export const SupportDeskPage: React.FC = () => {
  const { user } = useAuthStore();
  const canManageTickets = Boolean(
    (user?.roles || []).some((r) =>
      ['Founder', 'Super Admin', 'Branch Manager', 'HR Manager', 'Finance Manager', 'Sales Manager', 'Project Manager', 'Team Lead'].includes(r)
    )
  );
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [summary, setSummary] = useState<SupportSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [priorityFilter, setPriorityFilter] = useState<string>('ALL');

  // Modals
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [activeTicket, setActiveTicket] = useState<SupportTicket | null>(null);
  const [newCommentMessage, setNewCommentMessage] = useState('');
  const [isInternalComment, setIsInternalComment] = useState(false);

  // Create form state
  const [newTicket, setNewTicket] = useState({
    title: '',
    description: '',
    category: 'SOFTWARE_BUG',
    priority: 'MEDIUM',
    contact_name: '',
    contact_email: '',
  });

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      const params: Record<string, string> = {};
      if (statusFilter !== 'ALL') params.status = statusFilter;
      if (priorityFilter !== 'ALL') params.priority = priorityFilter;

      const [ticketsRes, summaryRes] = await Promise.all([
        api.get<SupportTicket[]>('/support/tickets', { params }),
        api.get<SupportSummary>('/support/summary'),
      ]);

      const ticketList = Array.isArray(ticketsRes.data)
        ? ticketsRes.data
        : ((ticketsRes.data as any)?.tickets || []);
      setTickets(ticketList);
      setSummary(summaryRes.data || null);
    } catch (err: any) {
      console.error('Failed to load support desk data:', err);
      setError(err?.response?.data?.detail || 'Unable to retrieve tickets from server.');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, priorityFilter]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleCreateTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTicket.title.trim()) return;

    try {
      setActionLoading(true);
      const res = await api.post<SupportTicket>('/support/tickets', {
        title: newTicket.title.trim(),
        description: newTicket.description.trim() || undefined,
        category: newTicket.category,
        priority: newTicket.priority,
        contact_name: newTicket.contact_name.trim() || undefined,
        contact_email: newTicket.contact_email.trim() || undefined,
      });

      setShowCreateModal(false);
      setNewTicket({
        title: '',
        description: '',
        category: 'SOFTWARE_BUG',
        priority: 'MEDIUM',
        contact_name: '',
        contact_email: '',
      });
      await fetchData();
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to create support ticket');
    } finally {
      setActionLoading(false);
    }
  };

  const handleUpdateStatus = async (ticketId: string, newStatus: string) => {
    try {
      setActionLoading(true);
      const res = await api.patch<SupportTicket>(`/support/tickets/${ticketId}`, {
        status: newStatus,
      });
      setTickets((prev) => prev.map((t) => (t.id === ticketId ? res.data : t)));
      if (activeTicket?.id === ticketId) {
        setActiveTicket(res.data);
      }
      const summaryRes = await api.get<SupportSummary>('/support/summary');
      setSummary(summaryRes.data);
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to update ticket status');
    } finally {
      setActionLoading(false);
    }
  };

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeTicket || !newCommentMessage.trim()) return;

    try {
      setActionLoading(true);
      const res = await api.post<TicketComment>(`/support/tickets/${activeTicket.id}/comments`, {
        message: newCommentMessage.trim(),
        is_internal: isInternalComment,
      });

      const updatedComments = [...(activeTicket.comments || []), res.data];
      const updatedTicket = { ...activeTicket, comments: updatedComments };
      setActiveTicket(updatedTicket);
      setTickets((prev) => prev.map((t) => (t.id === activeTicket.id ? updatedTicket : t)));
      setNewCommentMessage('');
      setIsInternalComment(false);
    } catch (err: any) {
      alert(err?.response?.data?.detail || 'Failed to post ticket comment');
    } finally {
      setActionLoading(false);
    }
  };

  const calculateSlaHours = (dueDateStr?: string | null) => {
    if (!dueDateStr) return null;
    const diff = new Date(dueDateStr).getTime() - Date.now();
    const hours = (diff / (1000 * 60 * 60)).toFixed(1);
    return Number(hours);
  };

  const ticketList = Array.isArray(tickets) ? tickets : [];
  const filteredTickets = ticketList.filter((t) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      t.ticket_number.toLowerCase().includes(q) ||
      t.title.toLowerCase().includes(q) ||
      (t.contact_name && t.contact_name.toLowerCase().includes(q)) ||
      t.category.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <LifeBuoy className="w-6 h-6 text-primary" />
            <h1 className="text-2xl font-bold text-gray-900">Support Desk & Service SLAs</h1>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Resolve internal employee IT queries and external client SLA tickets with strict timer tracking.
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <button
            onClick={() => fetchData()}
            disabled={loading}
            className="inline-flex items-center space-x-1.5 px-3 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 bg-white hover:bg-gray-50 transition-colors shadow-xs"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm"
          >
            <Plus className="w-4 h-4" />
            <span>New Support Ticket</span>
          </button>
        </div>
      </div>

      {/* Summary KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Open Tickets</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {summary ? `${summary.open_tickets} Active` : '—'}
          </div>
          <div className="text-xs text-primary font-medium mt-1">
            {summary ? `${summary.in_progress_tickets} in progress` : 'Loading...'}
          </div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Critical SLAs</div>
          <div className="text-2xl font-bold text-amber-600 mt-2">
            {summary ? summary.critical_sla_count : 0}
          </div>
          <div className="text-xs text-text-muted mt-1">Requiring immediate attention</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Resolved Tickets</div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">
            {summary ? summary.resolved_tickets : 0}
          </div>
          <div className="text-xs text-emerald-600 font-medium mt-1">Successfully closed</div>
        </div>
        <div className="bg-white p-5 rounded-xl border border-border shadow-xs">
          <div className="text-xs font-semibold text-text-muted uppercase">Total Volume</div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {summary ? summary.total_tickets : 0}
          </div>
          <div className="text-xs text-text-muted mt-1">All time tickets recorded</div>
        </div>
      </div>

      {/* Filter Toolbar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-white p-3 rounded-xl border border-border shadow-xs">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 text-gray-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search ticket #, title, contact..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full pl-9 pr-3 py-1.5 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary focus:border-primary"
          />
        </div>
        <div className="flex items-center space-x-2 w-full sm:w-auto">
          <Filter className="w-4 h-4 text-gray-400" />
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="text-xs py-1.5 px-2.5 rounded-lg border border-gray-300 bg-white text-gray-700"
          >
            <option value="ALL">All Statuses</option>
            <option value="OPEN">Open</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="WAITING_CLIENT">Waiting Client</option>
            <option value="RESOLVED">Resolved</option>
            <option value="CLOSED">Closed</option>
          </select>
          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="text-xs py-1.5 px-2.5 rounded-lg border border-gray-300 bg-white text-gray-700"
          >
            <option value="ALL">All Priorities</option>
            <option value="CRITICAL">Critical</option>
            <option value="HIGH">High</option>
            <option value="MEDIUM">Medium</option>
            <option value="LOW">Low</option>
          </select>
        </div>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-xl text-sm text-red-800 flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => fetchData()} className="text-red-700 underline font-semibold ml-2">Retry</button>
        </div>
      )}

      {/* Main Ticket Table */}
      <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
        {loading ? (
          <div className="py-16 text-center text-gray-500">
            <Loader2 className="w-8 h-8 animate-spin mx-auto text-primary mb-2" />
            <p className="text-sm">Fetching service tickets from HUMEEN OS backend...</p>
          </div>
        ) : filteredTickets.length === 0 ? (
          <div className="py-16 text-center text-gray-500">
            <LifeBuoy className="w-10 h-10 mx-auto text-gray-300 mb-2" />
            <p className="text-base font-medium text-gray-700">No support tickets found</p>
            <p className="text-xs text-gray-400 mt-1">Create a new ticket or adjust your filters.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
          <table className="w-full min-w-[780px] text-sm text-left">
            <thead className="bg-gray-50 text-xs font-semibold text-gray-500 uppercase border-b border-border">
              <tr>
                <th className="px-6 py-3">Ticket #</th>
                <th className="px-6 py-3">Subject & Requester</th>
                <th className="px-6 py-3">Category</th>
                <th className="px-6 py-3">Priority</th>
                <th className="px-6 py-3">SLA Timer</th>
                <th className="px-6 py-3">Status</th>
                <th className="px-6 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {filteredTickets.map((t) => {
                const slaHours = calculateSlaHours(t.sla_due_date);
                return (
                  <tr key={t.id} className="hover:bg-gray-50 transition-colors">
                    <td className="px-6 py-4 font-mono font-medium text-primary">
                      {t.ticket_number}
                    </td>
                    <td className="px-6 py-4">
                      <div className="font-medium text-gray-900">{t.title}</div>
                      <div className="text-xs text-gray-500">
                        {t.contact_name || 'Internal'} {t.contact_email ? `(${t.contact_email})` : ''}
                      </div>
                    </td>
                    <td className="px-6 py-4 text-xs font-medium text-gray-600">
                      {t.category.replace('_', ' ')}
                    </td>
                    <td className="px-6 py-4">
                      <span
                        className={`px-2 py-0.5 rounded text-[11px] font-bold uppercase ${
                          t.priority === 'CRITICAL'
                            ? 'bg-red-100 text-red-800'
                            : t.priority === 'HIGH'
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-blue-100 text-blue-800'
                        }`}
                      >
                        {t.priority}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-xs font-mono font-medium">
                      {t.status === 'RESOLVED' || t.status === 'CLOSED' ? (
                        <span className="text-emerald-600 flex items-center space-x-1">
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          <span>Met SLA</span>
                        </span>
                      ) : slaHours !== null ? (
                        slaHours <= 0 ? (
                          <span className="text-red-600 flex items-center space-x-1">
                            <AlertTriangle className="w-3.5 h-3.5" />
                            <span>Breached ({Math.abs(slaHours)}h ago)</span>
                          </span>
                        ) : (
                          <span className="text-amber-600 flex items-center space-x-1">
                            <Clock className="w-3.5 h-3.5" />
                            <span>{slaHours}h remaining</span>
                          </span>
                        )
                      ) : (
                        <span className="text-gray-400">N/A</span>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      <span
                        className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                          t.status === 'RESOLVED' || t.status === 'CLOSED'
                            ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                            : t.status === 'IN_PROGRESS'
                            ? 'bg-blue-50 text-blue-700 border border-blue-200'
                            : 'bg-amber-50 text-amber-700 border border-amber-200'
                        }`}
                      >
                        <span>{t.status.replace('_', ' ')}</span>
                      </span>
                    </td>
                    <td className="px-6 py-4 text-right">
                      <div className="flex items-center justify-end space-x-2">
                        {canManageTickets && t.status === 'OPEN' && (
                          <button
                            onClick={() => handleUpdateStatus(t.id, 'IN_PROGRESS')}
                            disabled={actionLoading}
                            className="text-xs px-2.5 py-1 bg-blue-50 hover:bg-blue-100 text-blue-700 rounded-md border border-blue-200 font-medium transition-colors"
                          >
                            Assign & Work
                          </button>
                        )}
                        {canManageTickets && t.status === 'IN_PROGRESS' && (
                          <button
                            onClick={() => handleUpdateStatus(t.id, 'RESOLVED')}
                            disabled={actionLoading}
                            className="text-xs px-2.5 py-1 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 rounded-md border border-emerald-200 font-medium transition-colors"
                          >
                            Resolve
                          </button>
                        )}
                        <button
                          onClick={() => setActiveTicket(t)}
                          className="text-xs px-2.5 py-1 bg-gray-50 hover:bg-gray-100 text-gray-700 rounded-md border border-gray-200 font-medium flex items-center space-x-1"
                        >
                          <MessageSquare className="w-3.5 h-3.5" />
                          <span>{t.comments?.length || 0}</span>
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          </div>
        )}
      </div>

      {/* Ticket Details & Comments Drawer / Modal */}
      {activeTicket && (
        <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full max-h-[90vh] flex flex-col shadow-2xl overflow-hidden animate-in fade-in">
            {/* Header */}
            <div className="px-6 py-4 border-b border-border flex items-center justify-between bg-gray-50">
              <div>
                <div className="flex items-center space-x-2">
                  <span className="font-mono text-sm font-bold text-primary">{activeTicket.ticket_number}</span>
                  <span
                    className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                      activeTicket.priority === 'CRITICAL'
                        ? 'bg-red-100 text-red-800'
                        : activeTicket.priority === 'HIGH'
                        ? 'bg-amber-100 text-amber-800'
                        : 'bg-blue-100 text-blue-800'
                    }`}
                  >
                    {activeTicket.priority}
                  </span>
                </div>
                <h3 className="text-lg font-bold text-gray-900 mt-1">{activeTicket.title}</h3>
              </div>
              <button
                onClick={() => setActiveTicket(null)}
                className="text-gray-400 hover:text-gray-600 p-1 rounded-lg"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Body */}
            <div className="p-6 overflow-y-auto space-y-5 flex-1">
              <div>
                <div className="text-xs font-semibold text-gray-500 uppercase">Requester / Contact</div>
                <div className="text-sm font-medium text-gray-800 mt-0.5">
                  {activeTicket.contact_name || 'Internal'} {activeTicket.contact_email ? `— ${activeTicket.contact_email}` : ''}
                </div>
              </div>

              {activeTicket.description && (
                <div>
                  <div className="text-xs font-semibold text-gray-500 uppercase">Description</div>
                  <div className="text-sm text-gray-700 mt-1 p-3 bg-gray-50 rounded-lg border border-gray-200 whitespace-pre-wrap">
                    {activeTicket.description}
                  </div>
                </div>
              )}

              {/* Status Switcher */}
              <div className="flex items-center justify-between p-3 bg-blue-50/60 rounded-xl border border-blue-100">
                <div className="text-xs font-medium text-blue-900">
                  Current Status: <span className="font-bold">{activeTicket.status}</span>
                </div>
                <div className="flex items-center space-x-2">
                  {activeTicket.status !== 'RESOLVED' && (
                    <button
                      onClick={() => handleUpdateStatus(activeTicket.id, 'RESOLVED')}
                      disabled={actionLoading}
                      className="px-3 py-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-medium"
                    >
                      Mark Resolved
                    </button>
                  )}
                  {activeTicket.status === 'RESOLVED' && (
                    <button
                      onClick={() => handleUpdateStatus(activeTicket.id, 'IN_PROGRESS')}
                      disabled={actionLoading}
                      className="px-3 py-1 bg-amber-600 hover:bg-amber-700 text-white rounded-lg text-xs font-medium"
                    >
                      Reopen
                    </button>
                  )}
                </div>
              </div>

              {/* Comments Thread */}
              <div>
                <div className="text-xs font-semibold text-gray-500 uppercase mb-3 flex items-center justify-between">
                  <span>Comments & Activity History</span>
                  <span className="text-gray-400 font-normal">{(activeTicket.comments || []).length} items</span>
                </div>
                <div className="space-y-3">
                  {(activeTicket.comments || []).length === 0 ? (
                    <p className="text-xs text-gray-400 italic">No notes or comments yet.</p>
                  ) : (
                    activeTicket.comments.map((c) => (
                      <div
                        key={c.id}
                        className={`p-3 rounded-lg border text-sm ${
                          c.is_internal
                            ? 'bg-amber-50/60 border-amber-200'
                            : 'bg-gray-50 border-gray-200'
                        }`}
                      >
                        <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                          <span className="font-medium text-gray-700">
                            {c.is_internal ? '🔒 Internal Staff Note' : 'Public Response'}
                          </span>
                          <span>{new Date(c.created_at).toLocaleString()}</span>
                        </div>
                        <p className="text-gray-800 whitespace-pre-wrap">{c.message}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {/* Add Comment Input */}
              <form onSubmit={handleAddComment} className="pt-3 border-t border-gray-200 space-y-2">
                <textarea
                  rows={2}
                  placeholder="Add a comment or internal resolution note..."
                  value={newCommentMessage}
                  onChange={(e) => setNewCommentMessage(e.target.value)}
                  className="w-full text-sm p-3 border border-gray-300 rounded-lg focus:outline-hidden focus:ring-2 focus:ring-primary"
                />
                <div className="flex items-center justify-between">
                  <label className="flex items-center space-x-2 text-xs text-gray-600 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={isInternalComment}
                      onChange={(e) => setIsInternalComment(e.target.checked)}
                      className="rounded border-gray-300 text-primary focus:ring-primary"
                    />
                    <span>Internal note (staff only)</span>
                  </label>
                  <button
                    type="submit"
                    disabled={actionLoading || !newCommentMessage.trim()}
                    className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-primary hover:bg-primary-hover disabled:opacity-50 text-white rounded-lg text-xs font-medium"
                  >
                    <Send className="w-3.5 h-3.5" />
                    <span>Post Comment</span>
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* New Support Ticket Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-2xl animate-in fade-in">
            <div className="flex items-center justify-between pb-4 border-b border-border">
              <h3 className="text-lg font-bold text-gray-900">Create New Support Ticket</h3>
              <button
                onClick={() => setShowCreateModal(false)}
                className="text-gray-400 hover:text-gray-600 p-1 rounded-lg"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateTicket} className="space-y-4 pt-4">
              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                  Ticket Subject / Title *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Coimbatore Hub backup router intermittent packet loss"
                  value={newTicket.title}
                  onChange={(e) => setNewTicket({ ...newTicket, title: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Category
                  </label>
                  <select
                    value={newTicket.category}
                    onChange={(e) => setNewTicket({ ...newTicket, category: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 bg-white"
                  >
                    <option value="CLIENT_PORTAL">Client Portal</option>
                    <option value="IT_HARDWARE">IT Hardware</option>
                    <option value="SOFTWARE_BUG">Software Bug</option>
                    <option value="PAYROLL">Payroll</option>
                    <option value="GENERAL">General</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Priority
                  </label>
                  <select
                    value={newTicket.priority}
                    onChange={(e) => setNewTicket({ ...newTicket, priority: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 bg-white"
                  >
                    <option value="LOW">Low (48h SLA)</option>
                    <option value="MEDIUM">Medium (24h SLA)</option>
                    <option value="HIGH">High (12h SLA)</option>
                    <option value="CRITICAL">Critical (4h SLA)</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Contact / Requester
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Apex Logistics or Staff Name"
                    value={newTicket.contact_name}
                    onChange={(e) => setNewTicket({ ...newTicket, contact_name: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                    Email Address
                  </label>
                  <input
                    type="email"
                    placeholder="requester@example.com"
                    value={newTicket.contact_email}
                    onChange={(e) => setNewTicket({ ...newTicket, contact_email: e.target.value })}
                    className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 uppercase mb-1">
                  Description / Incident Details
                </label>
                <textarea
                  rows={3}
                  placeholder="Detail the exact incident, steps to reproduce, or affected service..."
                  value={newTicket.description}
                  onChange={(e) => setNewTicket({ ...newTicket, description: e.target.value })}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-gray-300 focus:outline-hidden focus:ring-2 focus:ring-primary"
                />
              </div>

              <div className="flex items-center justify-end space-x-3 pt-3 border-t border-border">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-4 py-2 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={actionLoading}
                  className="inline-flex items-center space-x-1.5 px-4 py-2 bg-primary hover:bg-primary-hover disabled:opacity-50 text-white rounded-lg text-sm font-medium"
                >
                  {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                  <span>Create Ticket</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
