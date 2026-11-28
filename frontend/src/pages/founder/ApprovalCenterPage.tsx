import React, { useState, useEffect, useCallback } from 'react';
import {
  ShieldAlert,
  CheckCircle2,
  XCircle,
  Clock,
  AlertTriangle,
  RefreshCw,
  Search,
  Filter,
  Eye,
  Info,
  User,
  Bot,
  Calendar,
  Code,
  Check,
  X,
  FileText,
} from 'lucide-react';
import api from '../../services/api';
import { useAuthStore } from '../../stores/authStore';
import { FounderSubNav } from '../../components/layout/FounderSubNav';
import { extractErrorMessage } from '../../utils/errors';

export interface AIApproval {
  id: string;
  company_id: string;
  execution_id: string;
  requesting_agent_id: string;
  requesting_user_id: string;
  action_type: string;
  action_description: string;
  payload_json: string;
  risk_level: string;
  status: string;
  expires_at: string;
  reviewed_by?: string | null;
  reviewed_at?: string | null;
  review_comments?: string | null;
  execution_result?: string | null;
  created_at: string;
}

export const ApprovalCenterPage: React.FC = () => {
  const { user } = useAuthStore();
  const [approvals, setApprovals] = useState<AIApproval[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Filters & search
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [riskFilter, setRiskFilter] = useState<string>('ALL');
  const [agentFilter, setAgentFilter] = useState<string>('ALL');

  // Selected approval for detailed JSON viewing
  const [selectedApproval, setSelectedApproval] = useState<AIApproval | null>(null);

  // Modal for action confirmation
  const [actionModal, setActionModal] = useState<{
    approval: AIApproval;
    decision: 'APPROVED' | 'REJECTED';
  } | null>(null);
  const [reviewComments, setReviewComments] = useState<string>('');
  const [actionLoading, setActionLoading] = useState<boolean>(false);
  const [actionFeedback, setActionFeedback] = useState<{
    type: 'success' | 'error';
    message: string;
  } | null>(null);

  const fetchApprovals = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError(null);

    try {
      const response = await api.get<AIApproval[]>('/ai/approvals');
      setApprovals(response.data || []);
    } catch (err: any) {
      const msg = extractErrorMessage(err, 'Failed to load approvals');
      setError(msg);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchApprovals();
  }, [fetchApprovals]);

  const handleActionSubmit = async () => {
    if (!actionModal) return;

    setActionLoading(true);
    setActionFeedback(null);

    try {
      const { approval, decision } = actionModal;
      const res = await api.post<AIApproval>(`/ai/approvals/${approval.id}/action`, {
        status: decision,
        review_comments: reviewComments.trim() ? reviewComments.trim() : undefined,
      });

      setActionFeedback({
        type: 'success',
        message: `Action ${decision.toLowerCase()} successfully. ${
          res.data.execution_result ? `Result: ${res.data.execution_result}` : ''
        }`,
      });

      // Update list locally
      setApprovals((prev) => prev.filter((a) => a.id !== approval.id));
      setTimeout(() => {
        setActionModal(null);
        setReviewComments('');
        setActionFeedback(null);
      }, 1500);
    } catch (err: any) {
      const msg = extractErrorMessage(err, 'Failed to process approval action');
      setActionFeedback({
        type: 'error',
        message: msg,
      });
    } finally {
      setActionLoading(false);
    }
  };

  const calculateTimeRemaining = (expiresAt: string) => {
    const diff = new Date(expiresAt).getTime() - new Date().getTime();
    if (diff <= 0) return { label: 'Expired', expired: true };
    const hours = Math.floor(diff / (1000 * 60 * 60));
    const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
    return {
      label: `${hours}h ${minutes}m left`,
      expired: false,
    };
  };

  const parsePayload = (jsonStr: string) => {
    try {
      return JSON.parse(jsonStr);
    } catch {
      return { raw: jsonStr };
    }
  };

  // Filter approvals
  const filteredApprovals = approvals.filter((app) => {
    const matchesSearch =
      app.action_type.toLowerCase().includes(searchQuery.toLowerCase()) ||
      app.action_description.toLowerCase().includes(searchQuery.toLowerCase()) ||
      app.requesting_agent_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      app.id.toLowerCase().includes(searchQuery.toLowerCase());

    const matchesRisk = riskFilter === 'ALL' || app.risk_level === riskFilter;
    const matchesAgent = agentFilter === 'ALL' || app.requesting_agent_id === agentFilter;

    return matchesSearch && matchesRisk && matchesAgent;
  });

  const uniqueAgents = Array.from(new Set(approvals.map((a) => a.requesting_agent_id)));

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-800 border border-amber-200">
              Level B Governance
            </span>
            <span className="text-xs text-text-subtle font-mono">/api/v1/ai/approvals</span>
          </div>
          <h1 className="text-2xl font-bold text-text-main mt-1 flex items-center space-x-2">
            <ShieldAlert className="w-6 h-6 text-amber-600" />
            <span>AI Approval Management Center</span>
          </h1>
          <p className="text-sm text-text-muted mt-0.5">
            Founder oversight for high-risk write operations. Self-approval is strictly prevented by server-side policy.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={() => fetchApprovals(true)}
            disabled={refreshing}
            className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-border bg-white hover:bg-surface-secondary text-xs font-medium text-text-main transition-colors shadow-2xs"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-text-muted ${refreshing ? 'animate-spin' : ''}`} />
            <span>{refreshing ? 'Refreshing...' : 'Refresh Queue'}</span>
          </button>
        </div>
      </div>

      {/* Shared Sub-Navigation Bar */}
      <FounderSubNav pendingApprovalsCount={approvals.length} />

      {/* Governance Notice Card */}
      <div className="bg-gradient-to-r from-amber-50 to-orange-50 border border-amber-200 rounded-xl p-4 shadow-xs">
        <div className="flex items-start space-x-3">
          <ShieldAlert className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
          <div className="space-y-1 text-xs">
            <div className="font-semibold text-amber-900">
              Level B Governance Enforcement Protocol
            </div>
            <p className="text-amber-800 leading-relaxed">
              Every action displayed below has been intercepted by the AI Safety Middleware. 
              The backend will only execute the canonical database operation upon explicit Founder review.
              If an action was initiated by your session, <span className="font-semibold">self-approval is blocked</span> and another Founder must confirm.
            </p>
          </div>
        </div>
      </div>

      {/* Filters & Search Controls */}
      <div className="bg-white border border-border rounded-xl p-4 shadow-xs space-y-3">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-text-subtle" />
            <input
              type="text"
              placeholder="Search by action name, description, agent, or approval ID..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-4 py-2 border border-border rounded-lg text-xs bg-surface-primary text-text-main focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary"
            />
          </div>

          <div className="flex items-center space-x-2">
            <Filter className="w-4 h-4 text-text-subtle" />
            <select
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              className="border border-border rounded-lg px-2.5 py-1.5 text-xs bg-surface-primary text-text-main focus:outline-none focus:ring-2 focus:ring-primary/20"
            >
              <option value="ALL">All Risk Levels</option>
              <option value="HIGH">High Risk</option>
              <option value="CRITICAL">Critical Risk</option>
              <option value="MEDIUM">Medium Risk</option>
            </select>

            <select
              value={agentFilter}
              onChange={(e) => setAgentFilter(e.target.value)}
              className="border border-border rounded-lg px-2.5 py-1.5 text-xs bg-surface-primary text-text-main focus:outline-none focus:ring-2 focus:ring-primary/20"
            >
              <option value="ALL">All Agents</option>
              {uniqueAgents.map((ag) => (
                <option key={ag} value={ag}>
                  {ag}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      {loading ? (
        <div className="bg-white border border-border rounded-xl p-12 text-center shadow-xs">
          <RefreshCw className="w-8 h-8 text-primary animate-spin mx-auto mb-3" />
          <p className="text-sm font-medium text-text-main">Loading pending approvals...</p>
          <p className="text-xs text-text-muted mt-1">Checking Level B governance queue</p>
        </div>
      ) : error ? (
        <div className="bg-red-50 border border-red-200 rounded-xl p-6 text-center">
          <AlertTriangle className="w-8 h-8 text-red-600 mx-auto mb-2" />
          <h3 className="text-sm font-bold text-red-900">Failed to Load Approvals</h3>
          <p className="text-xs text-red-700 mt-1">{error}</p>
          <button
            onClick={() => fetchApprovals()}
            className="mt-3 px-3 py-1.5 rounded-lg bg-red-600 hover:bg-red-700 text-white text-xs font-semibold transition-colors"
          >
            Retry
          </button>
        </div>
      ) : filteredApprovals.length === 0 ? (
        <div className="bg-white border border-border rounded-xl p-12 text-center shadow-xs">
          <div className="w-12 h-12 rounded-full bg-emerald-50 border border-emerald-200 flex items-center justify-center mx-auto mb-3">
            <CheckCircle2 className="w-6 h-6 text-emerald-600" />
          </div>
          <h3 className="text-base font-bold text-text-main">Approval Queue is Clear</h3>
          <p className="text-xs text-text-muted mt-1 max-w-md mx-auto">
            {approvals.length === 0
              ? 'There are currently no Level B actions pending human founder authorization.'
              : 'No pending approvals match your current search and filter criteria.'}
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="text-xs font-semibold text-text-subtle uppercase tracking-wider px-1">
            Pending Queue ({filteredApprovals.length})
          </div>

          <div className="grid grid-cols-1 gap-4">
            {filteredApprovals.map((app) => {
              const countdown = calculateTimeRemaining(app.expires_at);
              const isSelfRequest = user?.id === app.requesting_user_id;
              const payload = parsePayload(app.payload_json);

              return (
                <div
                  key={app.id}
                  className="bg-white border border-border hover:border-border-strong rounded-xl p-5 shadow-xs transition-all space-y-4"
                >
                  {/* Card Top Row */}
                  <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2 border-b border-border/60 pb-3">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-bold text-primary bg-primary-light px-2 py-0.5 rounded">
                          {app.action_type}
                        </span>
                        <span
                          className={`text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-wider ${
                            app.risk_level === 'CRITICAL'
                              ? 'bg-red-100 text-red-700 border border-red-200'
                              : 'bg-amber-100 text-amber-700 border border-amber-200'
                          }`}
                        >
                          {app.risk_level} Risk
                        </span>
                        <span className="text-[11px] font-mono text-text-subtle">
                          ID: {app.id.substring(0, 8)}...
                        </span>
                      </div>
                      <p className="text-sm font-semibold text-text-main mt-1">
                        {app.action_description}
                      </p>
                    </div>

                    <div className="flex items-center space-x-2 text-xs">
                      <span
                        className={`inline-flex items-center space-x-1 px-2.5 py-1 rounded-full text-xs font-medium ${
                          countdown.expired
                            ? 'bg-gray-100 text-gray-600'
                            : 'bg-orange-50 text-orange-700 border border-orange-200'
                        }`}
                      >
                        <Clock className="w-3.5 h-3.5" />
                        <span>{countdown.label}</span>
                      </span>
                    </div>
                  </div>

                  {/* Context & Metadata Grid */}
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs bg-surface-secondary/60 p-3 rounded-lg border border-border/50">
                    <div>
                      <span className="text-text-subtle font-medium block">Requesting Specialist</span>
                      <span className="font-semibold text-text-main flex items-center space-x-1 mt-0.5">
                        <Bot className="w-3.5 h-3.5 text-primary" />
                        <span>{app.requesting_agent_id}</span>
                      </span>
                    </div>

                    <div>
                      <span className="text-text-subtle font-medium block">Initiated By User</span>
                      <span className="font-semibold text-text-main flex items-center space-x-1 mt-0.5">
                        <User className="w-3.5 h-3.5 text-text-muted" />
                        <span className="font-mono">
                          {isSelfRequest ? `${app.requesting_user_id.substring(0, 8)} (You)` : app.requesting_user_id.substring(0, 8)}
                        </span>
                      </span>
                    </div>

                    <div>
                      <span className="text-text-subtle font-medium block">Requested At</span>
                      <span className="text-text-main flex items-center space-x-1 mt-0.5">
                        <Calendar className="w-3.5 h-3.5 text-text-muted" />
                        <span>{new Date(app.created_at).toLocaleString()}</span>
                      </span>
                    </div>
                  </div>

                  {/* Self-approval Policy Warning */}
                  {isSelfRequest && (
                    <div className="bg-amber-50 border border-amber-200 rounded-lg p-2.5 text-xs text-amber-800 flex items-center space-x-2">
                      <AlertTriangle className="w-4 h-4 text-amber-600 flex-shrink-0" />
                      <span>
                        <strong>Self-Approval Blocked:</strong> You initiated this request. A second Founder/Super Admin must approve it. You may still reject/cancel it.
                      </span>
                    </div>
                  )}

                  {/* Card Bottom Row: Actions */}
                  <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                    <button
                      onClick={() => setSelectedApproval(app)}
                      className="inline-flex items-center space-x-1.5 text-xs font-semibold text-primary hover:text-primary-hover transition-colors"
                    >
                      <Eye className="w-3.5 h-3.5" />
                      <span>Inspect Payload Arguments ({Object.keys(payload).length} fields)</span>
                    </button>

                    <div className="flex items-center space-x-2">
                      <button
                        onClick={() => {
                          setActionModal({ approval: app, decision: 'REJECTED' });
                          setReviewComments('');
                        }}
                        className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg border border-red-200 bg-red-50 hover:bg-red-100 text-red-700 text-xs font-semibold transition-colors"
                      >
                        <X className="w-3.5 h-3.5" />
                        <span>Reject</span>
                      </button>

                      <button
                        onClick={() => {
                          setActionModal({ approval: app, decision: 'APPROVED' });
                          setReviewComments('');
                        }}
                        disabled={isSelfRequest}
                        title={isSelfRequest ? 'Self-approval is forbidden by policy' : 'Approve and execute'}
                        className={`inline-flex items-center space-x-1 px-4 py-1.5 rounded-lg text-xs font-semibold transition-colors shadow-xs ${
                          isSelfRequest
                            ? 'bg-gray-200 text-gray-500 cursor-not-allowed border border-gray-300'
                            : 'bg-emerald-600 hover:bg-emerald-700 text-white'
                        }`}
                      >
                        <Check className="w-3.5 h-3.5" />
                        <span>Approve & Execute</span>
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* ── Payload Inspector Modal ─────────────────────────────────────────── */}
      {selectedApproval && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full p-6 shadow-xl border border-border space-y-4 max-h-[85vh] flex flex-col">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div className="flex items-center space-x-2">
                <Code className="w-5 h-5 text-primary" />
                <h3 className="text-base font-bold text-text-main">
                  Tool Payload Inspector
                </h3>
              </div>
              <button
                onClick={() => setSelectedApproval(null)}
                className="p-1 rounded-lg hover:bg-surface-secondary text-text-muted transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="text-xs space-y-2">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-text-main">Action:</span>
                <span className="font-mono text-primary bg-primary-light px-2 py-0.5 rounded">
                  {selectedApproval.action_type}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="font-semibold text-text-main">Agent:</span>
                <span className="font-medium text-text-muted">{selectedApproval.requesting_agent_id}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="font-semibold text-text-main">Execution ID:</span>
                <span className="font-mono text-text-subtle text-[11px]">{selectedApproval.execution_id}</span>
              </div>
            </div>

            <div className="flex-1 overflow-y-auto">
              <div className="text-xs font-semibold text-text-subtle mb-1">JSON Payload Arguments:</div>
              <pre className="bg-slate-900 text-slate-100 p-4 rounded-xl text-xs font-mono overflow-x-auto leading-relaxed border border-slate-800">
                {JSON.stringify(parsePayload(selectedApproval.payload_json), null, 2)}
              </pre>
            </div>

            <div className="flex justify-end pt-2 border-t border-border">
              <button
                onClick={() => setSelectedApproval(null)}
                className="px-4 py-2 rounded-lg bg-surface-secondary hover:bg-surface-secondary/80 text-xs font-semibold text-text-main transition-colors"
              >
                Close Inspector
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── Approval Decision Confirmation Modal ────────────────────────────── */}
      {actionModal && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl border border-border space-y-4">
            <div className="flex items-center space-x-3">
              {actionModal.decision === 'APPROVED' ? (
                <div className="w-10 h-10 rounded-full bg-emerald-100 flex items-center justify-center">
                  <CheckCircle2 className="w-6 h-6 text-emerald-600" />
                </div>
              ) : (
                <div className="w-10 h-10 rounded-full bg-red-100 flex items-center justify-center">
                  <XCircle className="w-6 h-6 text-red-600" />
                </div>
              )}
              <div>
                <h3 className="text-base font-bold text-text-main">
                  {actionModal.decision === 'APPROVED' ? 'Confirm Approval' : 'Confirm Rejection'}
                </h3>
                <p className="text-xs text-text-muted">
                  Action: <span className="font-mono font-semibold">{actionModal.approval.action_type}</span>
                </p>
              </div>
            </div>

            <p className="text-xs text-text-muted leading-relaxed">
              {actionModal.decision === 'APPROVED'
                ? 'Approving this action will trigger synchronous server-side execution of the Level B write tool with the parameters stored in the database.'
                : 'Rejecting this action will cancel the operation and permanently update the approval status to REJECTED.'}
            </p>

            {/* Optional Comments */}
            <div>
              <label className="block text-xs font-semibold text-text-main mb-1">
                Review Comments (Optional):
              </label>
              <textarea
                rows={3}
                value={reviewComments}
                onChange={(e) => setReviewComments(e.target.value)}
                placeholder="Enter justification or audit notes for this decision..."
                className="w-full border border-border rounded-lg p-2.5 text-xs text-text-main bg-surface-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
              />
            </div>

            {/* Feedback Message */}
            {actionFeedback && (
              <div
                className={`p-3 rounded-lg text-xs font-medium ${
                  actionFeedback.type === 'success'
                    ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                    : 'bg-red-50 text-red-800 border border-red-200'
                }`}
              >
                {actionFeedback.message}
              </div>
            )}

            {/* Buttons */}
            <div className="flex justify-end items-center space-x-2 pt-2 border-t border-border">
              <button
                onClick={() => setActionModal(null)}
                disabled={actionLoading}
                className="px-4 py-2 rounded-lg border border-border text-xs font-semibold text-text-main hover:bg-surface-secondary transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleActionSubmit}
                disabled={actionLoading}
                className={`px-4 py-2 rounded-lg text-xs font-semibold text-white transition-colors flex items-center space-x-1.5 shadow-xs ${
                  actionModal.decision === 'APPROVED'
                    ? 'bg-emerald-600 hover:bg-emerald-700'
                    : 'bg-red-600 hover:bg-red-700'
                }`}
              >
                {actionLoading && <RefreshCw className="w-3.5 h-3.5 animate-spin" />}
                <span>
                  {actionLoading
                    ? 'Executing...'
                    : actionModal.decision === 'APPROVED'
                    ? 'Authorize & Execute'
                    : 'Confirm Rejection'}
                </span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
