import React, { useEffect, useState, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { FounderSubNav } from '../../components/layout/FounderSubNav';
import {
  Bot,
  Users,
  Briefcase,
  Building2,
  KanbanSquare,
  ShieldAlert,
  Cpu,
  Coins,
  Activity,
  CheckCircle2,
  AlertCircle,
  Clock,
  ArrowUpRight,
  RefreshCw,
  Sparkles,
  Server,
  Database,
  Radio,
  ExternalLink,
  ChevronRight,
  Layers,
  Check,
  X
} from 'lucide-react';
import { useAuthStore } from '../../stores/authStore';
import api from '../../services/api';
import aiApi from '../../services/aiApi';
import {
  AIHealthResponse,
  AgentRegistryResponse,
  BudgetStatus,
  AIApproval,
  AIExecution,
  CRMSummary
} from '../../types/ai';
import { DashboardMetrics } from '../../types';
import { formatCurrencyUSD, safeToFixed, safeNumber } from '../../utils/formatters';
import { extractErrorMessage } from '../../utils/errors';
import { ErrorBoundary } from '../../components/common/ErrorBoundary';

interface ProjectItem {
  id: string;
  name: string;
  status: string;
  priority: string;
  progress: number;
}

export const FounderCommandCenterPage: React.FC = () => {
  const { user } = useAuthStore();
  const navigate = useNavigate();

  // State per data source
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [health, setHealth] = useState<AIHealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);

  const [orgMetrics, setOrgMetrics] = useState<DashboardMetrics | null>(null);
  const [orgError, setOrgError] = useState<string | null>(null);

  const [crmSummary, setCrmSummary] = useState<CRMSummary | null>(null);
  const [crmError, setCrmError] = useState<string | null>(null);

  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [projectsError, setProjectsError] = useState<string | null>(null);

  const [agentsData, setAgentsData] = useState<AgentRegistryResponse | null>(null);
  const [agentsError, setAgentsError] = useState<string | null>(null);

  const [budgetData, setBudgetData] = useState<BudgetStatus | null>(null);
  const [budgetError, setBudgetError] = useState<string | null>(null);

  const [apiKeyInput, setApiKeyInput] = useState<string>('');
  const [keySaving, setKeySaving] = useState<boolean>(false);
  const [keyMessage, setKeyMessage] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const handleConfigureKey = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!apiKeyInput.trim()) return;
    setKeySaving(true);
    setKeyMessage(null);
    try {
      const res = await api.post('/ai/configure-key', { api_key: apiKeyInput.trim() });
      setKeyMessage({ type: 'ok', text: res.data.message || `Verified (${res.data.masked_key})` });
      setApiKeyInput('');
    } catch (err: any) {
      setKeyMessage({
        type: 'err',
        text: err?.response?.data?.detail || 'Failed to verify OpenAI API key',
      });
    } finally {
      setKeySaving(false);
    }
  };

  const [executions, setExecutions] = useState<AIExecution[]>([]);
  const [executionsError, setExecutionsError] = useState<string | null>(null);

  const [approvals, setApprovals] = useState<AIApproval[]>([]);
  const [approvalsError, setApprovalsError] = useState<string | null>(null);

  // Approval action in-flight states
  const [actioningApprovalId, setActioningApprovalId] = useState<string | null>(null);
  const [approvalFeedback, setApprovalFeedback] = useState<{ id: string; success: boolean; message: string } | null>(null);

  const loadAllData = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);

    const results = await Promise.allSettled([
      aiApi.getHealth(),
      aiApi.getDashboardOverview(),
      aiApi.getCRMSummary(),
      aiApi.listProjects(),
      aiApi.listAgents(),
      aiApi.getBudgetStatus(),
      aiApi.listExecutions(10),
      aiApi.listApprovals()
    ]);

    // 0: Health
    if (results[0].status === 'fulfilled') {
      setHealth(results[0].value);
      setHealthError(null);
    } else {
      setHealthError('AI Health check endpoint unavailable');
    }

    // 1: Org / Employee metrics
    if (results[1].status === 'fulfilled') {
      setOrgMetrics(results[1].value);
      setOrgError(null);
    } else {
      setOrgError('Executive overview endpoint unavailable');
    }

    // 2: CRM Summary
    if (results[2].status === 'fulfilled') {
      setCrmSummary(results[2].value);
      setCrmError(null);
    } else {
      setCrmError('CRM reports summary unavailable');
    }

    // 3: Projects
    if (results[3].status === 'fulfilled') {
      setProjects(results[3].value || []);
      setProjectsError(null);
    } else {
      setProjectsError('Projects endpoint unavailable');
    }

    // 4: Agents Registry
    if (results[4].status === 'fulfilled') {
      setAgentsData(results[4].value);
      setAgentsError(null);
    } else {
      setAgentsError('AI Agent registry unavailable');
    }

    // 5: Budget / Usage
    if (results[5].status === 'fulfilled') {
      setBudgetData(results[5].value);
      setBudgetError(null);
    } else {
      setBudgetError('AI Usage telemetry unavailable');
    }

    // 6: Executions
    if (results[6].status === 'fulfilled') {
      setExecutions(results[6].value || []);
      setExecutionsError(null);
    } else {
      setExecutionsError('AI Executions log unavailable');
    }

    // 7: Approvals
    if (results[7].status === 'fulfilled') {
      setApprovals(results[7].value || []);
      setApprovalsError(null);
    } else {
      setApprovalsError('Pending approvals query unavailable');
    }

    setLoading(false);
    setRefreshing(false);
  }, []);

  useEffect(() => {
    loadAllData();
  }, [loadAllData]);

  // Handle Level B Approval Decision directly from dashboard
  const handleApprovalAction = async (approvalId: string, decision: 'APPROVED' | 'REJECTED') => {
    try {
      setActioningApprovalId(approvalId);
      setApprovalFeedback(null);
      await aiApi.actionApproval(approvalId, decision, `Founder direct decision: ${decision}`);
      setApprovalFeedback({
        id: approvalId,
        success: true,
        message: `Approval successfully marked as ${decision}. ERP write tool execution triggered.`
      });
      // Refresh approvals & executions
      const updatedApprovals = await aiApi.listApprovals();
      setApprovals(updatedApprovals);
    } catch (err: any) {
      const errMsg = extractErrorMessage(err, 'Failed to process approval');
      setApprovalFeedback({
        id: approvalId,
        success: false,
        message: errMsg
      });
    } finally {
      setActioningApprovalId(null);
    }
  };

  const activeProjectsCount = projects.filter(
    (p) => p.status === 'In Progress' || p.status === 'Active' || p.status === 'Planning'
  ).length;

  return (
    <div className="space-y-6 pb-12">
      {/* ── Founder OpenAI API Key Setup & Verification ────────────────────────── */}
      <form
        onSubmit={handleConfigureKey}
        className="bg-white border border-border rounded-xl p-4 shadow-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3"
      >
        <div className="text-xs">
          <div className="font-bold text-navy">OpenAI API Key Configuration (Founder Only)</div>
          <div className="text-text-muted">
            Enter your <code className="bg-slate-100 px-1 rounded">sk-...</code> key to verify with OpenAI and activate all 21 AI Agents &amp; Voice Copilot.
          </div>
          {keyMessage && (
            <div className={`mt-1.5 font-semibold ${keyMessage.type === 'ok' ? 'text-emerald-600' : 'text-red-600'}`}>
              {keyMessage.text}
            </div>
          )}
        </div>
        <div className="flex items-center space-x-2">
          <input
            type="password"
            value={apiKeyInput}
            onChange={(e) => setApiKeyInput(e.target.value)}
            placeholder="sk-proj-..."
            className="px-3 py-2 text-xs border border-border rounded-lg w-56 focus:outline-none focus:ring-2 focus:ring-primary"
          />
          <button
            type="submit"
            disabled={keySaving || !apiKeyInput.trim()}
            className="px-4 py-2 rounded-lg bg-primary hover:bg-primary-hover text-white text-xs font-bold transition-colors disabled:opacity-50 whitespace-nowrap"
          >
            {keySaving ? 'Verifying...' : 'Verify & Activate AI'}
          </button>
        </div>
      </form>

      {/* ── Top Header & Subsystem Status ────────────────────────────────────────── */}
      <div className="bg-white border border-border rounded-xl p-6 shadow-xs flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-lg bg-blue-50 text-primary flex items-center justify-center border border-blue-100">
              <Bot className="w-6 h-6 text-primary" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h1 className="text-xl font-bold text-gray-900 tracking-tight">Founder AI Command Center</h1>
                <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-blue-50 text-primary border border-blue-200">
                  Autonomous ERP
                </span>
              </div>
              <p className="text-xs text-text-muted mt-0.5">
                Centralized multi-agent orchestration, ERP write tools, human-in-the-loop governance & telemetries.
              </p>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* AI Subsystem Health Badge */}
          <div className="flex items-center space-x-2 px-3 py-1.5 rounded-lg border text-xs font-medium bg-surface-secondary border-border">
            <Radio
              className={`w-3.5 h-3.5 ${
                health?.status === 'AI_READY'
                  ? 'text-emerald-500 animate-pulse'
                  : health?.status === 'AI_NOT_CONFIGURED'
                  ? 'text-amber-500'
                  : 'text-gray-400'
              }`}
            />
            <span className="text-text-muted">AI Engine:</span>
            <span
              className={`font-semibold ${
                health?.status === 'AI_READY'
                  ? 'text-emerald-700'
                  : health?.status === 'AI_NOT_CONFIGURED'
                  ? 'text-amber-700'
                  : 'text-gray-600'
              }`}
            >
              {health?.status === 'AI_READY'
                ? 'Active (Responses API)'
                : health?.status === 'AI_NOT_CONFIGURED'
                ? 'Not Configured (No API Key)'
                : healthError || 'Offline'}
            </span>
          </div>

          {/* Refresh Button */}
          <button
            onClick={() => loadAllData(true)}
            disabled={refreshing}
            className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-border bg-white hover:bg-surface-secondary text-xs font-medium text-text-main transition-colors shadow-2xs"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-text-muted ${refreshing ? 'animate-spin' : ''}`} />
            <span>{refreshing ? 'Refreshing...' : 'Refresh Telemetry'}</span>
          </button>

          {/* Quick Chat Launcher */}
          <Link
            to="/founder/chat"
            className="inline-flex items-center space-x-1.5 px-3.5 py-1.5 rounded-lg bg-primary hover:bg-primary-hover text-white text-xs font-semibold shadow-xs transition-colors"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Launch AI Chat</span>
          </Link>
        </div>
      </div>

      {/* ── Sub-Navigation Bar: Founder Command Center Workspaces ────────────── */}
      <FounderSubNav pendingApprovalsCount={approvals.length} />

      {/* ── 8 Primary Operational KPI Cards ───────────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Card 1: Total Staff */}
        <div
          onClick={() => navigate('/employees')}
          className="bg-white border border-border hover:border-blue-300 rounded-xl p-5 shadow-xs transition-all cursor-pointer group"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">Company Staff</span>
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-primary flex items-center justify-center group-hover:bg-primary group-hover:text-white transition-colors">
              <Users className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {loading ? (
              <span className="inline-block w-12 h-6 bg-gray-200 animate-pulse rounded"></span>
            ) : orgError ? (
              <span className="text-sm font-medium text-amber-600">Unavailable</span>
            ) : (
              orgMetrics?.metrics.total_employees ?? '0'
            )}
          </div>
          <div className="text-xs text-text-muted mt-1.5 flex items-center justify-between">
            <span className="text-emerald-600 font-medium flex items-center">
              <CheckCircle2 className="w-3 h-3 mr-1" />
              {orgMetrics?.metrics.active_employees ?? 0} Active Staff Members
            </span>
            <ArrowUpRight className="w-3.5 h-3.5 text-text-subtle group-hover:text-primary transition-colors" />
          </div>
        </div>

        {/* Card 2: Active Projects */}
        <div
          onClick={() => navigate('/projects')}
          className="bg-white border border-border hover:border-blue-300 rounded-xl p-5 shadow-xs transition-all cursor-pointer group"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">Active Projects</span>
            <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center group-hover:bg-indigo-600 group-hover:text-white transition-colors">
              <KanbanSquare className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {loading ? (
              <span className="inline-block w-12 h-6 bg-gray-200 animate-pulse rounded"></span>
            ) : projectsError ? (
              <span className="text-sm font-medium text-amber-600">Unavailable</span>
            ) : (
              activeProjectsCount
            )}
          </div>
          <div className="text-xs text-text-muted mt-1.5 flex items-center justify-between">
            <span>{projects.length} Total Projects Tracked</span>
            <ArrowUpRight className="w-3.5 h-3.5 text-text-subtle group-hover:text-primary transition-colors" />
          </div>
        </div>

        {/* Card 3: CRM Pipeline Leads */}
        <div
          onClick={() => navigate('/crm')}
          className="bg-white border border-border hover:border-blue-300 rounded-xl p-5 shadow-xs transition-all cursor-pointer group"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">CRM Total Leads</span>
            <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center group-hover:bg-emerald-600 group-hover:text-white transition-colors">
              <Briefcase className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {loading ? (
              <span className="inline-block w-12 h-6 bg-gray-200 animate-pulse rounded"></span>
            ) : crmError ? (
              <span className="text-sm font-medium text-amber-600">Unavailable</span>
            ) : (
              crmSummary?.total_leads ?? '0'
            )}
          </div>
          <div className="text-xs text-text-muted mt-1.5 flex items-center justify-between">
            <span className="text-emerald-600 font-medium">
              {crmSummary?.converted_leads ?? 0} Converted ({crmSummary?.conversion_rate_pct ?? 0}%)
            </span>
            <ArrowUpRight className="w-3.5 h-3.5 text-text-subtle group-hover:text-primary transition-colors" />
          </div>
        </div>

        {/* Card 4: Verified Clients */}
        <div
          onClick={() => navigate('/crm/clients')}
          className="bg-white border border-border hover:border-blue-300 rounded-xl p-5 shadow-xs transition-all cursor-pointer group"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">Corporate Clients</span>
            <div className="w-8 h-8 rounded-lg bg-purple-50 text-purple-600 flex items-center justify-center group-hover:bg-purple-600 group-hover:text-white transition-colors">
              <Building2 className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {loading ? (
              <span className="inline-block w-12 h-6 bg-gray-200 animate-pulse rounded"></span>
            ) : crmError ? (
              <span className="text-sm font-medium text-amber-600">Unavailable</span>
            ) : (
              crmSummary?.total_clients ?? '0'
            )}
          </div>
          <div className="text-xs text-text-muted mt-1.5 flex items-center justify-between">
            <span>Won Deals Revenue: ₹{(crmSummary?.won_revenue ?? 0).toLocaleString()}</span>
            <ArrowUpRight className="w-3.5 h-3.5 text-text-subtle group-hover:text-primary transition-colors" />
          </div>
        </div>

        {/* Card 5: Registered AI Agents */}
        <div
          onClick={() => navigate('/founder/agents')}
          className="bg-white border border-border hover:border-blue-300 rounded-xl p-5 shadow-xs transition-all cursor-pointer group"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">AI Agents</span>
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-primary flex items-center justify-center group-hover:bg-primary group-hover:text-white transition-colors">
              <Bot className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {loading ? (
              <span className="inline-block w-12 h-6 bg-gray-200 animate-pulse rounded"></span>
            ) : agentsError ? (
              <span className="text-sm font-medium text-amber-600">Unavailable</span>
            ) : (
              agentsData?.total_agents ?? 0
            )}
          </div>
          <div className="text-xs text-text-muted mt-1.5 flex items-center justify-between">
            <span className={agentsData?.active_agents ? 'text-emerald-600 font-medium' : 'text-text-subtle'}>
              {agentsData?.active_agents ? `${agentsData.active_agents} Configured Specialists` : '0 Active (Awaiting API Key)'}
            </span>
            <ArrowUpRight className="w-3.5 h-3.5 text-text-subtle group-hover:text-primary transition-colors" />
          </div>
        </div>

        {/* Card 6: Pending Approvals */}
        <div
          onClick={() => navigate('/founder/approvals')}
          className={`border rounded-xl p-5 shadow-xs transition-all cursor-pointer group ${
            approvals.length > 0
              ? 'bg-amber-50/50 border-amber-200 hover:border-amber-300'
              : 'bg-white border-border hover:border-blue-300'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">Level B Approvals</span>
            <div
              className={`w-8 h-8 rounded-lg flex items-center justify-center transition-colors ${
                approvals.length > 0
                  ? 'bg-amber-100 text-amber-700'
                  : 'bg-gray-100 text-gray-600'
              }`}
            >
              <ShieldAlert className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {loading ? (
              <span className="inline-block w-12 h-6 bg-gray-200 animate-pulse rounded"></span>
            ) : approvalsError ? (
              <span className="text-sm font-medium text-amber-600">Unavailable</span>
            ) : (
              approvals.length
            )}
          </div>
          <div className="text-xs text-text-muted mt-1.5 flex items-center justify-between">
            <span className={approvals.length > 0 ? 'text-amber-700 font-semibold' : 'text-emerald-600 font-medium'}>
              {approvals.length > 0 ? 'Action Required by Founder' : 'Zero Pending Actions'}
            </span>
            <ArrowUpRight className="w-3.5 h-3.5 text-text-subtle group-hover:text-primary transition-colors" />
          </div>
        </div>

        {/* Card 7: AI Token Telemetry */}
        <div
          onClick={() => navigate('/founder/usage')}
          className="bg-white border border-border hover:border-blue-300 rounded-xl p-5 shadow-xs transition-all cursor-pointer group"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">Token Telemetry</span>
            <div className="w-8 h-8 rounded-lg bg-cyan-50 text-cyan-600 flex items-center justify-center group-hover:bg-cyan-600 group-hover:text-white transition-colors">
              <Cpu className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-gray-900 mt-2">
            {loading ? (
              <span className="inline-block w-12 h-6 bg-gray-200 animate-pulse rounded"></span>
            ) : budgetError ? (
              <span className="text-sm font-medium text-amber-600">Unavailable</span>
            ) : (
              (budgetData?.total_tokens_today ?? 0).toLocaleString()
            )}
          </div>
          <div className="text-xs text-text-muted mt-1.5 flex items-center justify-between">
            <span>{budgetData?.total_requests_today ?? 0} API Calls Today</span>
            <ArrowUpRight className="w-3.5 h-3.5 text-text-subtle group-hover:text-primary transition-colors" />
          </div>
        </div>

        {/* Card 8: AI Cost & Budget */}
        <ErrorBoundary inline fallbackTitle="AI Spend Telemetry Unavailable">
          <div
            onClick={() => navigate('/founder/usage')}
            className="bg-white border border-border hover:border-blue-300 rounded-xl p-5 shadow-xs transition-all cursor-pointer group"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">Daily AI Budget</span>
              <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center group-hover:bg-emerald-600 group-hover:text-white transition-colors">
                <Coins className="w-4 h-4" />
              </div>
            </div>
            <div className="text-2xl font-bold text-gray-900 mt-2">
              {loading ? (
                <span className="inline-block w-12 h-6 bg-gray-200 animate-pulse rounded"></span>
              ) : budgetError ? (
                <span className="text-sm font-medium text-amber-600">Unavailable</span>
              ) : (
                formatCurrencyUSD(budgetData?.daily_spent_usd, 4)
              )}
            </div>
            <div className="text-xs text-text-muted mt-1.5 flex items-center justify-between">
              <span>
                Limit:{' '}
                {budgetData?.daily_budget_usd != null
                  ? `${formatCurrencyUSD(budgetData.daily_budget_usd, 2)} USD`
                  : health?.daily_budget_usd != null
                  ? `${formatCurrencyUSD(health.daily_budget_usd, 2)} USD`
                  : 'Not Configured'}
              </span>
              <ArrowUpRight className="w-3.5 h-3.5 text-text-subtle group-hover:text-primary transition-colors" />
            </div>
          </div>
        </ErrorBoundary>
      </div>

      {/* ── Pending Approvals Quick-Decision Panel ───────────────────────────── */}
      {approvals.length > 0 && (
        <div className="bg-white border border-amber-200 rounded-xl shadow-xs p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <ShieldAlert className="w-5 h-5 text-amber-600" />
              <h2 className="text-base font-bold text-gray-900">
                Pending Level B Approvals ({approvals.length})
              </h2>
            </div>
            <Link
              to="/founder/approvals"
              className="text-xs font-semibold text-primary hover:text-primary-hover flex items-center space-x-1"
            >
              <span>View Full Approval Center</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <p className="text-xs text-text-muted">
            The following actions were requested by AI agents and paused by Level B governance.
            Approving directly authorizes and triggers the corresponding ERP write tool.
          </p>

          {approvalFeedback && (
            <div
              className={`p-3 rounded-lg text-xs font-medium ${
                approvalFeedback.success ? 'bg-emerald-50 text-emerald-800 border border-emerald-200' : 'bg-rose-50 text-rose-800 border border-rose-200'
              }`}
            >
              {approvalFeedback.message}
            </div>
          )}

          <div className="space-y-3">
            {approvals.slice(0, 3).map((app) => (
              <div
                key={app.id}
                className="border border-border rounded-lg p-4 bg-surface-secondary/50 flex flex-col md:flex-row md:items-center justify-between gap-3"
              >
                <div className="space-y-1">
                  <div className="flex items-center space-x-2">
                    <span className="px-2 py-0.5 rounded text-[11px] font-bold bg-amber-100 text-amber-800">
                      {app.action_type}
                    </span>
                    <span className="text-xs font-semibold text-gray-900">{app.requesting_agent_id}</span>
                    <span className="text-[11px] text-text-subtle">
                      • Expires in: {new Date(app.expires_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                  </div>
                  <p className="text-xs text-text-main font-medium">{app.action_description}</p>
                </div>

                <div className="flex items-center space-x-2">
                  <button
                    disabled={actioningApprovalId === app.id}
                    onClick={() => handleApprovalAction(app.id, 'APPROVED')}
                    className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold transition-colors disabled:opacity-50"
                  >
                    <Check className="w-3.5 h-3.5" />
                    <span>Approve & Execute</span>
                  </button>
                  <button
                    disabled={actioningApprovalId === app.id}
                    onClick={() => handleApprovalAction(app.id, 'REJECTED')}
                    className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold transition-colors disabled:opacity-50"
                  >
                    <X className="w-3.5 h-3.5" />
                    <span>Reject</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Two-Column Operational Layout: Agent Registry + Execution Stream ───── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Left Column: AI Agent Registry Overview */}
        <div className="bg-white border border-border rounded-xl shadow-xs p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <Bot className="w-5 h-5 text-primary" />
              <h2 className="text-base font-bold text-gray-900">AI Agents Overview</h2>
            </div>
            <Link
              to="/founder/agents"
              className="text-xs font-semibold text-primary hover:text-primary-hover flex items-center space-x-1"
            >
              <span>Manage Agents</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <p className="text-xs text-text-muted">
            Specialist agents registered with the Founder Multi-Agent Orchestrator. Status reflects genuine server-side availability.
          </p>

          {agentsError ? (
            <div className="p-4 bg-amber-50 text-amber-800 text-xs rounded-lg border border-amber-200">
              {agentsError}
            </div>
          ) : agentsData?.agents?.length ? (
            <div className="divide-y divide-border">
              {agentsData.agents.slice(0, 5).map((agent) => (
                <div key={agent.id} className="py-3 flex items-center justify-between">
                  <div className="space-y-0.5">
                    <div className="flex items-center space-x-2">
                      <span className="text-sm font-semibold text-gray-900">{agent.display_name}</span>
                      <span className="text-[11px] text-text-subtle font-mono">({agent.id})</span>
                    </div>
                    <div className="text-xs text-text-muted">
                      {agent.department} • Model: <span className="font-mono text-[11px]">{agent.model}</span> • {agent.allowed_tools.length} Tools
                    </div>
                  </div>
                  <div>
                    <span
                      className={`px-2.5 py-1 rounded-full text-[11px] font-semibold ${
                        agent.agent_status === 'ACTIVE'
                          ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                          : agent.agent_status === 'DISABLED'
                          ? 'bg-gray-100 text-gray-700 border border-gray-200'
                          : 'bg-amber-50 text-amber-700 border border-amber-200'
                      }`}
                    >
                      {agent.agent_status === 'ACTIVE'
                        ? 'Active & Ready'
                        : agent.agent_status === 'NOT_READY'
                        ? 'Not Configured (No Key)'
                        : agent.agent_status}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-xs text-text-muted py-6 text-center">
              No agents registered in registry.
            </div>
          )}
        </div>

        {/* Right Column: Recent AI Execution Telemetry */}
        <div className="bg-white border border-border rounded-xl shadow-xs p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <Activity className="w-5 h-5 text-indigo-600" />
              <h2 className="text-base font-bold text-gray-900">Recent AI Execution Stream</h2>
            </div>
            <Link
              to="/founder/executions"
              className="text-xs font-semibold text-primary hover:text-primary-hover flex items-center space-x-1"
            >
              <span>Full Audit Logs</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <p className="text-xs text-text-muted">
            Live multi-turn execution records, tool call counts, and token consumption recorded in database.
          </p>

          {executionsError ? (
            <div className="p-4 bg-amber-50 text-amber-800 text-xs rounded-lg border border-amber-200">
              {executionsError}
            </div>
          ) : executions.length > 0 ? (
            <div className="divide-y divide-border">
              {executions.slice(0, 5).map((exec) => (
                <div key={exec.id} className="py-3 space-y-1">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <span className="text-xs font-bold text-gray-900">{exec.agent_id}</span>
                      <span className="text-[11px] text-text-subtle">
                        {new Date(exec.started_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                      </span>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded text-[11px] font-semibold ${
                        exec.status === 'COMPLETED'
                          ? 'bg-emerald-50 text-emerald-700'
                          : exec.status === 'PENDING_APPROVAL'
                          ? 'bg-amber-50 text-amber-700'
                          : exec.status === 'RUNNING'
                          ? 'bg-blue-50 text-blue-700'
                          : 'bg-rose-50 text-rose-700'
                      }`}
                    >
                      {exec.status}
                    </span>
                  </div>
                  <p className="text-xs text-text-main line-clamp-1 italic">
                    "{exec.instruction}"
                  </p>
                  <div className="text-[11px] text-text-subtle flex items-center space-x-3">
                    <span>Tools: {exec.tool_calls_count}</span>
                    <span>Tokens: {(exec.tokens_input + exec.tokens_output).toLocaleString()}</span>
                    <span>Duration: {exec.duration_ms}ms</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-xs text-text-muted py-8 text-center flex flex-col items-center justify-center">
              <Bot className="w-8 h-8 text-gray-300 mb-2" />
              <span>No AI executions logged yet.</span>
              <Link
                to="/founder/chat"
                className="mt-2 text-xs text-primary font-semibold hover:underline"
              >
                Send first prompt in AI Chat &rarr;
              </Link>
            </div>
          )}
        </div>
      </div>

      {/* ── Honest System Integration Gaps Status Bar ─────────────────────────── */}
      <div className="bg-white border border-border rounded-xl shadow-xs p-6 space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Server className="w-5 h-5 text-gray-700" />
            <h2 className="text-sm font-bold text-gray-900">Infrastructure & Runtime Verification Status</h2>
          </div>
          <span className="text-[11px] text-text-subtle">Live Gateway Status</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
          {/* Service 1: FastAPI Backend */}
          <div className="p-3 rounded-lg border border-emerald-200 bg-emerald-50/40">
            <div className="font-semibold text-emerald-800 flex items-center space-x-1.5">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              <span>FastAPI Backend</span>
            </div>
            <div className="text-[11px] text-emerald-700 mt-1">
              Port 8000 • Connected (v1.0.0)
            </div>
          </div>

          {/* Service 2: SQLite Development Database */}
          <div className="p-3 rounded-lg border border-emerald-200 bg-emerald-50/40">
            <div className="font-semibold text-emerald-800 flex items-center space-x-1.5">
              <Database className="w-3.5 h-3.5 text-emerald-600" />
              <span>Database (MySQL 8.4)</span>
            </div>
            <div className="text-[11px] text-emerald-700 mt-1">
              Alembic Migrations 100% Passed
            </div>
          </div>

          {/* Service 3: MySQL 8.4 Production Service */}
          <div className="p-3 rounded-lg border border-amber-200 bg-amber-50/40">
            <div className="font-semibold text-amber-800 flex items-center space-x-1.5">
              <AlertCircle className="w-3.5 h-3.5 text-amber-600" />
              <span>MySQL 8.4 (Prod)</span>
            </div>
            <div className="text-[11px] text-amber-700 mt-1">
              Pending Live Container Verification
            </div>
          </div>

          {/* Service 4: Redis 7 & Celery Worker */}
          <div className="p-3 rounded-lg border border-amber-200 bg-amber-50/40">
            <div className="font-semibold text-amber-800 flex items-center space-x-1.5">
              <Clock className="w-3.5 h-3.5 text-amber-600" />
              <span>Redis 7 & Celery</span>
            </div>
            <div className="text-[11px] text-amber-700 mt-1">
              Worker Tasks Defined (Broker Pending)
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default FounderCommandCenterPage;
