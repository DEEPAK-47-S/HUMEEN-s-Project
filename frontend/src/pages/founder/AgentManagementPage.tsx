import React, { useEffect, useState, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { FounderSubNav } from '../../components/layout/FounderSubNav';
import {
  Bot,
  Cpu,
  ShieldAlert,
  Coins,
  Activity,
  Layers,
  Server,
  Radio,
  CheckCircle2,
  AlertCircle,
  Clock,
  ArrowRight,
  RefreshCw,
  Search,
  Filter,
  Wrench,
  ChevronDown,
  ChevronUp,
  Sparkles,
  Info
} from 'lucide-react';
import aiApi from '../../services/aiApi';
import { AgentMetadata, AgentRegistryResponse, AIExecution, AIHealthResponse } from '../../types/ai';
import { extractErrorMessage } from '../../utils/errors';

export const AgentManagementPage: React.FC = () => {
  const navigate = useNavigate();
  const [agents, setAgents] = useState<AgentMetadata[]>([]);
  const [activeCount, setActiveCount] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [health, setHealth] = useState<AIHealthResponse | null>(null);

  // Execution stats cache per agent
  const [agentExecutions, setAgentExecutions] = useState<Record<string, { count: number; lastRun?: string }>>({});

  // Filter & Search states
  const [searchTerm, setSearchTerm] = useState<string>('');
  const [departmentFilter, setDepartmentFilter] = useState<string>('ALL');
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [expandedAgentId, setExpandedAgentId] = useState<string | null>(null);

  const fetchAgentsData = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);

    try {
      const [registryRes, healthRes] = await Promise.all([
        aiApi.listAgents(),
        aiApi.getHealth().catch(() => null)
      ]);

      setAgents(registryRes.agents || []);
      setActiveCount(registryRes.active_agents || 0);
      setHealth(healthRes);
      setError(null);

      // Fetch execution stats for each agent in parallel
      const statsMap: Record<string, { count: number; lastRun?: string }> = {};
      await Promise.allSettled(
        (registryRes.agents || []).map(async (ag) => {
          try {
            const execs = await aiApi.listExecutions(5, ag.id);
            statsMap[ag.id] = {
              count: execs.length,
              lastRun: execs.length > 0 ? execs[0].started_at : undefined
            };
          } catch {
            statsMap[ag.id] = { count: 0 };
          }
        })
      );
      setAgentExecutions(statsMap);
    } catch (err: any) {
      setError(extractErrorMessage(err, 'Failed to load agent registry'));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchAgentsData();
  }, [fetchAgentsData]);

  // Derived filter options
  const departments = ['ALL', ...Array.from(new Set(agents.map((a) => a.department)))];

  const filteredAgents = agents.filter((agent) => {
    const matchesSearch =
      agent.display_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      agent.id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      agent.description.toLowerCase().includes(searchTerm.toLowerCase()) ||
      agent.allowed_tools.some((t) => t.toLowerCase().includes(searchTerm.toLowerCase()));

    const matchesDept = departmentFilter === 'ALL' || agent.department === departmentFilter;

    const matchesStatus =
      statusFilter === 'ALL' ||
      (statusFilter === 'ACTIVE' && agent.agent_status === 'ACTIVE') ||
      (statusFilter === 'NOT_READY' && agent.agent_status === 'NOT_READY') ||
      (statusFilter === 'IMPLEMENTED' && agent.allowed_tools.length > 0) ||
      (statusFilter === 'ROADMAP' && agent.allowed_tools.length === 0);

    return matchesSearch && matchesDept && matchesStatus;
  });

  return (
    <div className="space-y-6 pb-12">
      {/* ── Top Header ────────────────────────────────────────────────────────── */}
      <div className="bg-white border border-border rounded-xl p-6 shadow-xs flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-lg bg-blue-50 text-primary flex items-center justify-center border border-blue-100">
              <Cpu className="w-6 h-6 text-primary" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h1 className="text-xl font-bold text-gray-900 tracking-tight">AI Agent Management Center</h1>
                <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-blue-50 text-primary border border-blue-200">
                  Registry & Tools Matrix
                </span>
              </div>
              <p className="text-xs text-text-muted mt-0.5">
                Inspect registered domain specialists, permitted ERP tools, execution policies and live operational readiness.
              </p>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={() => fetchAgentsData(true)}
            disabled={refreshing}
            className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-border bg-white hover:bg-surface-secondary text-xs font-medium text-text-main transition-colors shadow-2xs"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-text-muted ${refreshing ? 'animate-spin' : ''}`} />
            <span>{refreshing ? 'Refreshing...' : 'Refresh Registry'}</span>
          </button>
          <Link
            to="/founder/chat"
            className="inline-flex items-center space-x-1.5 px-3.5 py-1.5 rounded-lg bg-primary hover:bg-primary-hover text-white text-xs font-semibold shadow-xs transition-colors"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>Chat with Orchestrator</span>
          </Link>
        </div>
      </div>

      {/* ── Sub-Navigation Bar: Founder Command Center Workspaces ────────────── */}
      <FounderSubNav />

      {/* ── Operational Status Banner & Legend ─────────────────────────────────── */}
      <div className="bg-white border border-border rounded-xl p-5 shadow-xs space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <Info className="w-4 h-4 text-primary" />
            <span className="text-xs font-bold text-gray-900">Registry Operational Architecture & Legend</span>
          </div>
          <span className="text-xs text-text-muted">
            Total Agents: <strong className="text-gray-900">{agents.length}</strong> • Active Specialists: <strong className="text-emerald-700">{activeCount}</strong>
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
          <div className="p-3 rounded-lg border border-emerald-200 bg-emerald-50/40">
            <div className="font-semibold text-emerald-900 flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
              <span>Available & Active</span>
            </div>
            <p className="text-[11px] text-emerald-800 mt-1">
              Agent code, read/write tools, and live OpenAI API connection verified.
            </p>
          </div>

          <div className="p-3 rounded-lg border border-amber-200 bg-amber-50/40">
            <div className="font-semibold text-amber-900 flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-amber-500"></span>
              <span>Not Configured (No Key)</span>
            </div>
            <p className="text-[11px] text-amber-800 mt-1">
              Fully implemented with ERP tools; awaiting live <code className="bg-amber-100 px-1 py-0.2 rounded font-mono">OPENAI_API_KEY</code>.
            </p>
          </div>

          <div className="p-3 rounded-lg border border-gray-200 bg-gray-50/60">
            <div className="font-semibold text-gray-800 flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-gray-400"></span>
              <span>Roadmap / Pending Spec</span>
            </div>
            <p className="text-[11px] text-gray-600 mt-1">
              Domain agent spec registered for future Phase 4–6 milestones (Finance, Support, etc.).
            </p>
          </div>

          <div className="p-3 rounded-lg border border-rose-200 bg-rose-50/40">
            <div className="font-semibold text-rose-900 flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-rose-500"></span>
              <span>Disabled / Error</span>
            </div>
            <p className="text-[11px] text-rose-800 mt-1">
              Deactivated via configuration flag or stopped due to policy violation.
            </p>
          </div>
        </div>
      </div>

      {/* ── Search & Filter Controls ─────────────────────────────────────────── */}
      <div className="bg-white border border-border rounded-xl p-4 shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-3 text-xs">
        <div className="flex-1 max-w-md relative">
          <Search className="w-3.5 h-3.5 text-text-subtle absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search agents by name, department, ID or tool name..."
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-border focus:border-primary focus:ring-1 focus:ring-primary outline-hidden text-xs"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center space-x-1.5">
            <Filter className="w-3.5 h-3.5 text-text-muted" />
            <span className="text-text-muted">Department:</span>
            <select
              value={departmentFilter}
              onChange={(e) => setDepartmentFilter(e.target.value)}
              className="px-2.5 py-1.5 rounded-lg border border-border bg-white text-xs text-text-main outline-hidden"
            >
              {departments.map((dept) => (
                <option key={dept} value={dept}>
                  {dept}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center space-x-1.5">
            <span className="text-text-muted">Status:</span>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-2.5 py-1.5 rounded-lg border border-border bg-white text-xs text-text-main outline-hidden"
            >
              <option value="ALL">All Statuses</option>
              <option value="ACTIVE">Live Active Only</option>
              <option value="NOT_READY">Not Configured (No Key)</option>
              <option value="IMPLEMENTED">Implemented Specialists (4)</option>
              <option value="ROADMAP">Roadmap Specs (5)</option>
            </select>
          </div>
        </div>
      </div>

      {/* ── Agent Table / Cards ────────────────────────────────────────────────── */}
      {loading ? (
        <div className="bg-white border border-border rounded-xl p-12 text-center text-xs text-text-muted space-y-2">
          <RefreshCw className="w-6 h-6 text-primary animate-spin mx-auto" />
          <div>Loading registered AI agent specifications...</div>
        </div>
      ) : error ? (
        <div className="bg-rose-50 border border-rose-200 text-rose-800 p-6 rounded-xl text-xs space-y-1">
          <div className="font-bold flex items-center space-x-1.5">
            <AlertCircle className="w-4 h-4 text-rose-600" />
            <span>Failed to Query Agent Registry</span>
          </div>
          <p>{error}</p>
        </div>
      ) : filteredAgents.length === 0 ? (
        <div className="bg-white border border-border rounded-xl p-12 text-center text-xs text-text-muted space-y-2">
          <Bot className="w-8 h-8 text-gray-300 mx-auto" />
          <div>No agents match your search and filter criteria.</div>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredAgents.map((agent) => {
            const isExpanded = expandedAgentId === agent.id;
            const stats = agentExecutions[agent.id];
            const isImplemented = agent.allowed_tools.length > 0;

            return (
              <div
                key={agent.id}
                className="bg-white border border-border rounded-xl shadow-xs overflow-hidden transition-all hover:border-blue-200"
              >
                {/* Agent Card Header */}
                <div className="p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                  <div className="flex items-start space-x-3.5">
                    <div
                      className={`w-10 h-10 rounded-lg flex items-center justify-center shrink-0 border ${
                        agent.agent_status === 'ACTIVE'
                          ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                          : isImplemented
                          ? 'bg-blue-50 text-primary border-blue-200'
                          : 'bg-gray-100 text-gray-500 border-gray-200'
                      }`}
                    >
                      <Bot className="w-5 h-5" />
                    </div>

                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="text-base font-bold text-gray-900">{agent.display_name}</h3>
                        <span className="px-2 py-0.5 rounded text-[11px] font-mono bg-gray-100 text-gray-700">
                          {agent.id}
                        </span>
                        <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-blue-50 text-primary border border-blue-100">
                          {agent.department}
                        </span>
                      </div>
                      <p className="text-xs text-text-muted leading-relaxed max-w-3xl">
                        {agent.description}
                      </p>
                    </div>
                  </div>

                  {/* Operational Status & Quick Actions */}
                  <div className="flex flex-wrap items-center gap-2.5 self-start lg:self-center shrink-0">
                    <span
                      className={`px-3 py-1 rounded-full text-xs font-semibold flex items-center space-x-1.5 ${
                        agent.agent_status === 'ACTIVE'
                          ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                          : agent.agent_status === 'NOT_READY' && isImplemented
                          ? 'bg-amber-50 text-amber-700 border border-amber-200'
                          : agent.agent_status === 'DISABLED'
                          ? 'bg-rose-50 text-rose-700 border border-rose-200'
                          : 'bg-gray-100 text-gray-600 border border-gray-200'
                      }`}
                    >
                      <span
                        className={`w-1.5 h-1.5 rounded-full ${
                          agent.agent_status === 'ACTIVE'
                            ? 'bg-emerald-500 animate-pulse'
                            : agent.agent_status === 'NOT_READY' && isImplemented
                            ? 'bg-amber-500'
                            : agent.agent_status === 'DISABLED'
                            ? 'bg-rose-500'
                            : 'bg-gray-400'
                        }`}
                      ></span>
                      <span>
                        {agent.agent_status === 'ACTIVE'
                          ? stats?.count
                            ? 'Operational (Verified)'
                            : 'Configured (Ready)'
                          : isImplemented
                          ? 'Implemented (No API Key)'
                          : 'Roadmap Spec (Phase 4-6)'}
                      </span>
                    </span>

                    {/* Chat Action */}
                    {isImplemented && (
                      <Link
                        to={`/founder/chat?agent=${agent.id}`}
                        className="inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg bg-primary hover:bg-primary-hover text-white text-xs font-semibold transition-colors shadow-2xs"
                      >
                        <Sparkles className="w-3.5 h-3.5" />
                        <span>Chat</span>
                      </Link>
                    )}

                    {/* Expand Tools Toggle */}
                    {isImplemented && (
                      <button
                        onClick={() => setExpandedAgentId(isExpanded ? null : agent.id)}
                        className="inline-flex items-center space-x-1 px-2.5 py-1.5 rounded-lg border border-border text-xs font-medium text-text-muted hover:text-text-main hover:bg-surface-secondary transition-colors"
                      >
                        <Wrench className="w-3.5 h-3.5" />
                        <span>{agent.allowed_tools.length} Tools</span>
                        {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                      </button>
                    )}
                  </div>
                </div>

                {/* Telemetry & Metadata Strip */}
                <div className="bg-surface-secondary/40 border-t border-border px-5 py-2.5 text-xs text-text-muted flex flex-wrap items-center justify-between gap-4">
                  <div className="flex flex-wrap items-center gap-4">
                    <span>
                      Model: <strong className="font-mono text-gray-800">{agent.model}</strong>
                    </span>
                    <span>•</span>
                    <span>
                      Execution Policy: <strong className="font-mono text-gray-800">{agent.execution_policy}</strong>
                    </span>
                    <span>•</span>
                    <span>
                      Max Turns: <strong className="text-gray-800">{agent.max_turns}</strong>
                    </span>
                  </div>

                  <div className="flex items-center space-x-4">
                    <span>
                      Recent Runs: <strong className="text-gray-900">{stats?.count ?? 0}</strong>
                    </span>
                    {stats?.lastRun && (
                      <span>
                        Last Executed: <strong className="text-gray-900">{new Date(stats.lastRun).toLocaleString()}</strong>
                      </span>
                    )}
                  </div>
                </div>

                {/* Expanded Tools Panel */}
                {isExpanded && isImplemented && (
                  <div className="border-t border-border p-5 bg-white space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <Wrench className="w-4 h-4 text-primary" />
                        <h4 className="text-xs font-bold text-gray-900">
                          Registered ERP Tools for {agent.display_name} ({agent.allowed_tools.length})
                        </h4>
                      </div>
                      <span className="text-[11px] text-text-subtle font-mono">
                        Level A Direct + Level B Human-in-the-Loop Governance
                      </span>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2">
                      {agent.allowed_tools.map((toolName) => {
                        const isLevelBApproval = [
                          'approve_leave_application',
                          'reject_leave_application',
                          'approve_attendance_correction',
                          'update_employee_record',
                          'create_deal',
                          'create_project'
                        ].includes(toolName);

                        const isLevelAWrite = [
                          'apply_leave',
                          'create_lead',
                          'update_lead',
                          'move_lead_stage',
                          'create_task',
                          'update_task',
                          'assign_project_member',
                          'update_milestone'
                        ].includes(toolName);

                        const isDelegation = [
                          'dispatch_hr_agent',
                          'dispatch_crm_agent',
                          'dispatch_project_agent',
                          'generate_executive_summary'
                        ].includes(toolName);

                        const categoryLabel = isLevelBApproval
                          ? 'Level B'
                          : isLevelAWrite
                          ? 'Level A'
                          : isDelegation
                          ? 'Delegation'
                          : 'Read';

                        return (
                          <div
                            key={toolName}
                            className={`p-2 rounded-lg border text-xs font-mono flex items-center justify-between ${
                              isLevelBApproval
                                ? 'bg-amber-50/60 border-amber-200 text-amber-900'
                                : isLevelAWrite
                                ? 'bg-blue-50/60 border-blue-200 text-primary'
                                : isDelegation
                                ? 'bg-purple-50/60 border-purple-200 text-purple-900'
                                : 'bg-gray-50 border-gray-200 text-gray-800'
                            }`}
                          >
                            <span className="truncate">{toolName}</span>
                            <span
                              className={`text-[9px] px-1.5 py-0.2 rounded font-bold uppercase ${
                                isLevelBApproval
                                  ? 'bg-amber-200 text-amber-800'
                                  : isLevelAWrite
                                  ? 'bg-blue-200 text-blue-800'
                                  : isDelegation
                                  ? 'bg-purple-200 text-purple-800'
                                  : 'bg-gray-200 text-gray-700'
                              }`}
                            >
                              {categoryLabel}
                            </span>
                          </div>
                        );
                      })}
                    </div>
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

export default AgentManagementPage;
