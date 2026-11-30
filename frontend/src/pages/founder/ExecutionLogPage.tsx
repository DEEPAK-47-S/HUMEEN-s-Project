import React, { useState, useEffect, useCallback } from 'react';
import {
  Layers,
  Search,
  Filter,
  RefreshCw,
  CheckCircle2,
  XCircle,
  Clock,
  AlertTriangle,
  Bot,
  User,
  Eye,
  X,
  Copy,
  Check,
  Zap,
  Coins,
  ArrowRight,
  Code,
  ShieldAlert,
} from 'lucide-react';
import api from '../../services/api';
import { FounderSubNav } from '../../components/layout/FounderSubNav';
import { safeToFixed, formatCurrencyUSD } from '../../utils/formatters';
import { extractErrorMessage } from '../../utils/errors';

export interface AIExecution {
  id: string;
  conversation_id?: string | null;
  user_id?: string | null;
  agent_id: string;
  parent_execution_id?: string | null;
  status: string;
  instruction: string;
  output?: string | null;
  error_message?: string | null;
  turns_count: number;
  tool_calls_count: number;
  tokens_input: number;
  tokens_output: number;
  duration_ms: number;
  estimated_cost?: number | string | null;
  started_at: string;
  completed_at?: string | null;
}

export const ExecutionLogPage: React.FC = () => {
  const [executions, setExecutions] = useState<AIExecution[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [agentFilter, setAgentFilter] = useState<string>('ALL');

  // Detail Modal
  const [selectedExecution, setSelectedExecution] = useState<AIExecution | null>(null);
  const [copiedField, setCopiedField] = useState<string | null>(null);

  const fetchExecutions = useCallback(
    async (isRefresh = false) => {
      if (isRefresh) setRefreshing(true);
      else setLoading(true);
      setError(null);

      try {
        const params: Record<string, any> = { limit: 100 };
        if (agentFilter !== 'ALL') {
          params.agent_id = agentFilter;
        }

        const res = await api.get<AIExecution[]>('/ai/executions', { params });
        setExecutions(res.data || []);
      } catch (err: any) {
        setError(extractErrorMessage(err, 'Failed to load execution logs'));
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [agentFilter]
  );

  useEffect(() => {
    fetchExecutions();
  }, [fetchExecutions]);

  const copyToClipboard = (text: string, fieldName: string) => {
    navigator.clipboard.writeText(text);
    setCopiedField(fieldName);
    setTimeout(() => setCopiedField(null), 2000);
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'COMPLETED':
        return (
          <span className="inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 border border-emerald-200">
            <CheckCircle2 className="w-3 h-3 text-emerald-600" />
            <span>COMPLETED</span>
          </span>
        );
      case 'APPROVAL_REQUIRED':
        return (
          <span className="inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-800 border border-amber-200">
            <ShieldAlert className="w-3 h-3 text-amber-600" />
            <span>APPROVAL REQ</span>
          </span>
        );
      case 'FAILED':
        return (
          <span className="inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-red-100 text-red-800 border border-red-200">
            <XCircle className="w-3 h-3 text-red-600" />
            <span>FAILED</span>
          </span>
        );
      case 'STARTED':
      default:
        return (
          <span className="inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-100 text-blue-800 border border-blue-200">
            <Clock className="w-3 h-3 text-blue-600 animate-spin" />
            <span>RUNNING</span>
          </span>
        );
    }
  };

  const filteredExecutions = executions.filter((ex) => {
    const matchesSearch =
      ex.instruction.toLowerCase().includes(searchQuery.toLowerCase()) ||
      ex.agent_id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      ex.id.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (ex.output && ex.output.toLowerCase().includes(searchQuery.toLowerCase()));

    const matchesStatus = statusFilter === 'ALL' || ex.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-100 text-indigo-800 border border-indigo-200">
              Agent Audit Stream
            </span>
            <span className="text-xs text-text-subtle font-mono">/api/v1/ai/executions</span>
          </div>
          <h1 className="text-2xl font-bold text-text-main mt-1 flex items-center space-x-2">
            <Layers className="w-6 h-6 text-indigo-600" />
            <span>AI Execution Logs & Audit Trail</span>
          </h1>
          <p className="text-sm text-text-muted mt-0.5">
            Immutable inspection log for multi-agent prompt executions, tool invocations, tokens, and errors.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={() => fetchExecutions(true)}
            disabled={refreshing}
            className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-border bg-white hover:bg-surface-secondary text-xs font-medium text-text-main transition-colors shadow-2xs"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-text-muted ${refreshing ? 'animate-spin' : ''}`} />
            <span>{refreshing ? 'Refreshing...' : 'Refresh Logs'}</span>
          </button>
        </div>
      </div>

      {/* Shared Sub-Navigation Bar */}
      <FounderSubNav />

      {/* Filter and Search Bar */}
      <div className="bg-white border border-border rounded-xl p-4 shadow-xs space-y-3">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-text-subtle" />
            <input
              type="text"
              placeholder="Search prompt instruction, agent ID, execution ID, or output response..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-4 py-2 border border-border rounded-lg text-xs bg-surface-primary text-text-main focus:outline-none focus:ring-2 focus:ring-primary/20"
            />
          </div>

          <div className="flex items-center space-x-2">
            <Filter className="w-4 h-4 text-text-subtle" />
            <select
              value={agentFilter}
              onChange={(e) => setAgentFilter(e.target.value)}
              className="border border-border rounded-lg px-2.5 py-1.5 text-xs bg-surface-primary text-text-main focus:outline-none focus:ring-2 focus:ring-primary/20"
            >
              <option value="ALL">All Specialist Agents</option>
              <option value="founder_orchestrator">founder_orchestrator</option>
              <option value="hr_specialist">hr_specialist</option>
              <option value="crm_specialist">crm_specialist</option>
              <option value="project_specialist">project_specialist</option>
            </select>

            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="border border-border rounded-lg px-2.5 py-1.5 text-xs bg-surface-primary text-text-main focus:outline-none focus:ring-2 focus:ring-primary/20"
            >
              <option value="ALL">All Statuses</option>
              <option value="COMPLETED">COMPLETED</option>
              <option value="APPROVAL_REQUIRED">APPROVAL_REQUIRED</option>
              <option value="FAILED">FAILED</option>
              <option value="STARTED">STARTED</option>
            </select>
          </div>
        </div>
      </div>

      {/* Error state */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-xs text-red-800 flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <AlertTriangle className="w-4 h-4 text-red-600 flex-shrink-0" />
            <span>{error}</span>
          </div>
          <button
            onClick={() => fetchExecutions()}
            className="text-red-700 font-semibold underline hover:text-red-900"
          >
            Retry
          </button>
        </div>
      )}

      {/* Executions Table */}
      {loading ? (
        <div className="bg-white border border-border rounded-xl p-12 text-center shadow-xs">
          <RefreshCw className="w-8 h-8 text-primary animate-spin mx-auto mb-3" />
          <p className="text-sm font-medium text-text-main">Loading execution audit trail...</p>
        </div>
      ) : filteredExecutions.length === 0 ? (
        <div className="bg-white border border-border rounded-xl p-12 text-center shadow-xs">
          <Layers className="w-10 h-10 text-text-subtle mx-auto mb-3" />
          <h3 className="text-base font-bold text-text-main">No Executions Found</h3>
          <p className="text-xs text-text-muted mt-1 max-w-sm mx-auto">
            {executions.length === 0
              ? 'No agent executions have been recorded in the database yet. Launch a session in AI Chat to record an audit trail.'
              : 'No executions match your current filter criteria.'}
          </p>
        </div>
      ) : (
        <div className="bg-white border border-border rounded-xl shadow-xs overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface-secondary/70 border-b border-border text-text-subtle font-semibold">
                <tr>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Hierarchy</th>
                  <th className="py-3 px-4">Agent Specialist</th>
                  <th className="py-3 px-4">Instruction Prompt</th>
                  <th className="py-3 px-4">Duration</th>
                  <th className="py-3 px-4">Tokens</th>
                  <th className="py-3 px-4">Tools Called</th>
                  <th className="py-3 px-4">Time</th>
                  <th className="py-3 px-4 text-right">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/60">
                {filteredExecutions.map((ex) => {
                  const isChild = !!ex.parent_execution_id;
                  const childCount = executions.filter((c) => c.parent_execution_id === ex.id).length;

                  return (
                    <tr key={ex.id} className="hover:bg-surface-secondary/40 transition-colors">
                      <td className="py-3 px-4 whitespace-nowrap">
                        {getStatusBadge(ex.status)}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        {isChild ? (
                          <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-purple-50 text-purple-700 border border-purple-200">
                            <span>↳ Child (Delegated)</span>
                          </span>
                        ) : childCount > 0 ? (
                          <span className="inline-flex items-center space-x-1 px-2 py-0.5 rounded text-[10px] font-semibold bg-blue-50 text-blue-700 border border-blue-200">
                            <span>Root ({childCount} children)</span>
                          </span>
                        ) : (
                          <span className="text-[11px] text-text-subtle font-mono">Direct</span>
                        )}
                      </td>
                      <td className="py-3 px-4 font-mono font-semibold text-primary whitespace-nowrap">
                        {ex.agent_id}
                      </td>
                      <td className="py-3 px-4 max-w-xs truncate text-text-main font-medium">
                        {ex.instruction}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap text-text-muted font-mono">
                        {ex.duration_ms} ms
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap text-text-muted font-mono">
                        {((ex.tokens_input || 0) + (ex.tokens_output || 0)).toLocaleString()}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap">
                        <span className="px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 font-bold text-[11px]">
                          {ex.tool_calls_count || 0}
                        </span>
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap text-text-subtle">
                        {new Date(ex.started_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                      </td>
                      <td className="py-3 px-4 text-right whitespace-nowrap">
                        <button
                          onClick={() => setSelectedExecution(ex)}
                          className="inline-flex items-center space-x-1 text-primary hover:text-primary-hover font-semibold transition-colors"
                        >
                          <Eye className="w-3.5 h-3.5" />
                          <span>Inspect</span>
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── Execution Detail Drawer / Modal ──────────────────────────────────── */}
      {selectedExecution && (
        <div className="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-3xl w-full p-6 shadow-xl border border-border space-y-4 max-h-[90vh] flex flex-col">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div className="flex items-center space-x-2">
                <Layers className="w-5 h-5 text-indigo-600" />
                <h3 className="text-base font-bold text-text-main">
                  Execution Audit Inspector
                </h3>
                {getStatusBadge(selectedExecution.status)}
              </div>
              <button
                onClick={() => setSelectedExecution(null)}
                className="p-1 rounded-lg hover:bg-surface-secondary text-text-muted transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-surface-secondary p-3.5 rounded-xl text-xs border border-border/60">
              <div>
                <span className="text-text-subtle font-medium block">Agent ID</span>
                <span className="font-mono font-bold text-primary mt-0.5 block">
                  {selectedExecution.agent_id}
                </span>
              </div>
              <div>
                <span className="text-text-subtle font-medium block">Duration</span>
                <span className="font-mono font-semibold text-text-main mt-0.5 block">
                  {selectedExecution.duration_ms} ms
                </span>
              </div>
              <div>
                <span className="text-text-subtle font-medium block">Token Total</span>
                <span className="font-mono font-semibold text-text-main mt-0.5 block">
                  {(
                    (selectedExecution.tokens_input || 0) +
                    (selectedExecution.tokens_output || 0)
                  ).toLocaleString()}{' '}
                  (in: {selectedExecution.tokens_input || 0}, out: {selectedExecution.tokens_output || 0})
                </span>
              </div>
              <div>
                <span className="text-text-subtle font-medium block">Estimated Cost</span>
                <span className="font-mono font-semibold text-emerald-700 mt-0.5 block">
                  {formatCurrencyUSD(selectedExecution.estimated_cost, 5)}
                </span>
              </div>
            </div>

            <div className="flex-1 overflow-y-auto space-y-4 text-xs">
              {/* Instruction Prompt */}
              <div>
                <div className="flex items-center justify-between font-semibold text-text-main mb-1">
                  <span>User Prompt / Task Instruction:</span>
                  <button
                    onClick={() => copyToClipboard(selectedExecution.instruction, 'instruction')}
                    className="text-primary hover:text-primary-hover flex items-center space-x-1 font-normal"
                  >
                    {copiedField === 'instruction' ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
                    <span>{copiedField === 'instruction' ? 'Copied' : 'Copy Prompt'}</span>
                  </button>
                </div>
                <div className="p-3 bg-surface-primary rounded-lg border border-border text-text-main font-mono whitespace-pre-wrap leading-relaxed">
                  {selectedExecution.instruction}
                </div>
              </div>

              {/* Agent Output Response */}
              {selectedExecution.output && (
                <div>
                  <div className="flex items-center justify-between font-semibold text-text-main mb-1">
                    <span>Specialist Response Output:</span>
                    <button
                      onClick={() => copyToClipboard(selectedExecution.output || '', 'output')}
                      className="text-primary hover:text-primary-hover flex items-center space-x-1 font-normal"
                    >
                      {copiedField === 'output' ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
                      <span>{copiedField === 'output' ? 'Copied' : 'Copy Output'}</span>
                    </button>
                  </div>
                  <div className="p-3 bg-surface-primary rounded-lg border border-border text-text-main whitespace-pre-wrap leading-relaxed">
                    {selectedExecution.output}
                  </div>
                </div>
              )}

              {/* Error Message if present */}
              {selectedExecution.error_message && (
                <div>
                  <div className="font-semibold text-red-800 mb-1 flex items-center space-x-1">
                    <AlertTriangle className="w-3.5 h-3.5 text-red-600" />
                    <span>Execution Error Details:</span>
                  </div>
                  <pre className="p-3 bg-red-50 text-red-900 rounded-lg border border-red-200 font-mono text-[11px] whitespace-pre-wrap">
                    {selectedExecution.error_message}
                  </pre>
                </div>
              )}

              {/* Audit Metadata */}
              <div className="p-3 bg-slate-900 text-slate-100 rounded-lg font-mono text-[11px] space-y-1">
                <div>Execution ID: {selectedExecution.id}</div>
                <div>Parent Execution ID: {selectedExecution.parent_execution_id ? (
                  <button
                    onClick={() => {
                      const parent = executions.find(e => e.id === selectedExecution.parent_execution_id);
                      if (parent) setSelectedExecution(parent);
                    }}
                    className="text-blue-400 hover:underline"
                  >
                    {selectedExecution.parent_execution_id} (Click to inspect)
                  </button>
                ) : 'None (Root Execution)'}</div>
                <div>Conversation ID: {selectedExecution.conversation_id || 'None (Direct Call)'}</div>
                <div>User ID: {selectedExecution.user_id || 'System / Service'}</div>
                <div>Started At: {selectedExecution.started_at}</div>
                <div>Completed At: {selectedExecution.completed_at || 'Pending / Aborted'}</div>
                <div>Turns Count: {selectedExecution.turns_count}</div>
                <div>Tool Invocations Count: {selectedExecution.tool_calls_count}</div>
              </div>

              {/* Delegated Child Executions if any */}
              {executions.filter(c => c.parent_execution_id === selectedExecution.id).length > 0 && (
                <div className="p-3 bg-purple-50 border border-purple-200 rounded-lg space-y-2">
                  <span className="font-semibold text-purple-900 block text-xs">
                    Delegated Specialist Executions ({executions.filter(c => c.parent_execution_id === selectedExecution.id).length}):
                  </span>
                  <div className="space-y-1">
                    {executions.filter(c => c.parent_execution_id === selectedExecution.id).map(child => (
                      <div key={child.id} className="flex items-center justify-between bg-white p-2 rounded border border-purple-100">
                        <span className="font-mono text-purple-800 font-bold">{child.agent_id}</span>
                        <span className="text-[10px] text-text-muted">{child.status}</span>
                        <button
                          onClick={() => setSelectedExecution(child)}
                          className="text-xs font-semibold text-primary hover:underline"
                        >
                          Inspect Child &rarr;
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="flex justify-end pt-2 border-t border-border">
              <button
                onClick={() => setSelectedExecution(null)}
                className="px-4 py-2 rounded-lg bg-surface-secondary hover:bg-surface-secondary/80 text-xs font-semibold text-text-main transition-colors"
              >
                Close Inspector
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
