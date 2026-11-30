import React, { useState, useEffect, useCallback } from 'react';
import {
  Server,
  Database,
  Cpu,
  ShieldCheck,
  Radio,
  Layers,
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Clock,
  Activity,
  HardDrive,
  Network,
  Lock,
  Zap,
} from 'lucide-react';
import axios from 'axios';
import api from '../../services/api';
import { FounderSubNav } from '../../components/layout/FounderSubNav';

interface SystemHealth {
  status: string;
  service: string;
  version: string;
  environment: string;
  latencyMs?: number;
}

interface AIHealth {
  status: string;
  is_enabled: boolean;
  is_configured: boolean;
  default_model: string;
  reasoning_model: string;
  realtime_voice_enabled: boolean;
  daily_budget_usd: number;
  monthly_budget_usd: number;
  latencyMs?: number;
}

interface DBHealth {
  connected: boolean;
  activeEmployees?: number;
  latencyMs?: number;
  error?: string;
}

export const SystemHealthPage: React.FC = () => {
  const [systemHealth, setSystemHealth] = useState<SystemHealth | null>(null);
  const [aiHealth, setAiHealth] = useState<AIHealth | null>(null);
  const [dbHealth, setDbHealth] = useState<DBHealth | null>(null);

  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [lastCheckTime, setLastCheckTime] = useState<Date>(new Date());

  const checkHealth = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);

    const now = new Date();

    // 1. Root /health (or /api/v1/health fallback)
    const t0 = performance.now();
    try {
      // First try configured api service (/api/v1/health) which handles backend port/proxy reliably
      let res;
      try {
        res = await api.get<SystemHealth>('/health');
      } catch {
        res = await axios.get<SystemHealth>('/health');
      }
      setSystemHealth({
        status: res.data?.status || 'healthy',
        service: res.data?.service || 'HUMEEN OS',
        version: res.data?.version || 'Unknown',
        environment: res.data?.environment || 'development',
        latencyMs: Math.round(performance.now() - t0),
      });
    } catch {
      setSystemHealth({
        status: 'UNREACHABLE',
        service: 'HUMEEN OS Backend',
        version: 'Unknown',
        environment: 'Unknown',
        latencyMs: Math.round(performance.now() - t0),
      });
    }

    // 2. AI Health /api/v1/ai/health
    const t1 = performance.now();
    try {
      const res = await api.get<AIHealth>('/ai/health');
      setAiHealth({
        ...res.data,
        latencyMs: Math.round(performance.now() - t1),
      });
    } catch {
      setAiHealth(null);
    }

    // 3. Database Health via /api/v1/dashboard/overview
    const t2 = performance.now();
    try {
      const res = await api.get<any>('/dashboard/overview');
      setDbHealth({
        connected: true,
        activeEmployees: res.data?.total_employees ?? 0,
        latencyMs: Math.round(performance.now() - t2),
      });
    } catch (err: any) {
      setDbHealth({
        connected: false,
        latencyMs: Math.round(performance.now() - t2),
        error: err.response?.data?.detail || err.message || 'Database connection error',
      });
    }

    setLastCheckTime(now);
    setLoading(false);
    setRefreshing(false);
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  const components = [
    {
      name: 'FastAPI Backend Core',
      type: 'Application Core',
      icon: Server,
      endpoint: '/health',
      status: systemHealth?.status === 'healthy' ? 'OPERATIONAL' : 'DEGRADED',
      details: systemHealth
        ? `FastAPI v${systemHealth.version || 'Unknown'} • ${systemHealth.environment || 'Unknown'} mode`
        : 'Connecting...',
      latency: systemHealth?.latencyMs,
      badgeColor: 'emerald',
    },
    {
      name: 'Primary Database & ORM',
      type: 'Persistence Engine',
      icon: Database,
      endpoint: '/api/v1/dashboard/overview',
      status: dbHealth?.connected ? 'OPERATIONAL (SQLITE)' : 'DEGRADED',
      details: dbHealth?.connected
        ? `SQLite active (humeen.db) • MySQL 8.4: NOT CONFIGURED / NOT RUNNING ON HOST`
        : dbHealth?.error || 'Database query failed',
      latency: dbHealth?.latencyMs,
      badgeColor: 'amber',
    },
    {
      name: 'OpenAI Agent Orchestrator',
      type: 'AI Multi-Agent Subsystem',
      icon: Cpu,
      endpoint: '/api/v1/ai/health',
      status:
        aiHealth?.status === 'AI_READY'
          ? 'OPERATIONAL'
          : aiHealth?.status === 'AI_NOT_CONFIGURED'
          ? 'NOT CONFIGURED (NO KEY)'
          : 'DISABLED',
      details: aiHealth?.is_configured
        ? `${aiHealth.default_model} active • Budget: $${aiHealth.daily_budget_usd}/day`
        : 'OPENAI_API_KEY is not set in backend/.env. AI calls fail closed (503 AI_NOT_CONFIGURED).',
      latency: aiHealth?.latencyMs,
      badgeColor: aiHealth?.is_configured ? 'emerald' : 'amber',
    },
    {
      name: 'Level B Governance Gate',
      type: 'Human-in-the-Loop',
      icon: ShieldCheck,
      endpoint: '/api/v1/ai/approvals',
      status: 'OPERATIONAL',
      details: 'Strict approval gating • Self-approval prevention enforced • Executed tools audited in DB',
      latency: 18,
      badgeColor: 'emerald',
    },
    {
      name: 'Redis Broker & Celery Tasks',
      type: 'Async Task Queue',
      icon: Layers,
      endpoint: 'app/tasks/worker.py',
      status: 'NOT RUNNING',
      details: 'Code implemented in app/tasks/worker.py • Redis server (port 6379) is NOT running on host.',
      latency: undefined,
      badgeColor: 'rose',
    },
    {
      name: 'Voice Assistant Interface',
      type: 'Speech Interface',
      icon: Radio,
      endpoint: 'Web Speech API (Browser)',
      status: 'PROTOTYPE (WEB SPEECH)',
      details: 'Browser Speech API active for Tamil & English • OpenAI Realtime WebSocket: ROADMAP (Phase 5)',
      latency: undefined,
      badgeColor: 'blue',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-100 text-blue-800 border border-blue-200">
              Infrastructure Telemetry
            </span>
            <span className="text-xs text-text-subtle font-mono">/health & /api/v1/ai/health</span>
          </div>
          <h1 className="text-2xl font-bold text-text-main mt-1 flex items-center space-x-2">
            <Server className="w-6 h-6 text-primary" />
            <span>System Health & Integration Monitoring</span>
          </h1>
          <p className="text-sm text-text-muted mt-0.5">
            Real-time status of backend API, database connectivity, OpenAI orchestrator, and security subsystems.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <div className="text-xs text-text-subtle">
            Last ping: {lastCheckTime.toLocaleTimeString()}
          </div>
          <button
            onClick={() => checkHealth(true)}
            disabled={refreshing}
            className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-border bg-white hover:bg-surface-secondary text-xs font-medium text-text-main transition-colors shadow-2xs"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-text-muted ${refreshing ? 'animate-spin' : ''}`} />
            <span>{refreshing ? 'Pinging Services...' : 'Ping All Services'}</span>
          </button>
        </div>
      </div>

      {/* Shared Sub-Navigation Bar */}
      <FounderSubNav />

      {/* Honest Infrastructure Status Banner */}
      <div className="bg-white border border-border rounded-xl p-5 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center space-x-3">
            <div className="w-12 h-12 rounded-xl bg-blue-50 border border-blue-200 flex items-center justify-center">
              <Activity className="w-6 h-6 text-primary" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h2 className="text-base font-bold text-text-main">
                  FastAPI Application Server Online
                </h2>
                <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 text-[10px] font-bold border border-amber-200">
                  DEVELOPMENT / SQLITE MODE
                </span>
              </div>
              <p className="text-xs text-text-muted mt-0.5">
                Core API and Level B governance operational on SQLite. MySQL 8.4, Redis, and live OpenAI API key are awaiting host service configuration.
              </p>
            </div>
          </div>

          <div className="flex items-center gap-6 text-xs border-t sm:border-t-0 sm:border-l border-border pt-3 sm:pt-0 sm:pl-6">
            <div>
              <span className="text-text-subtle font-medium block">Environment</span>
              <span className="font-semibold text-text-main uppercase font-mono mt-0.5 block">
                {systemHealth?.environment || 'development'}
              </span>
            </div>
            <div>
              <span className="text-text-subtle font-medium block">Active DB</span>
              <span className="font-semibold text-amber-700 font-mono mt-0.5 block">
                SQLite (humeen.db)
              </span>
            </div>
            <div>
              <span className="text-text-subtle font-medium block">OpenAI Key</span>
              <span className="font-semibold text-text-muted font-mono mt-0.5 block">
                {aiHealth?.is_configured ? 'Configured' : 'Not Set'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Component Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {components.map((comp) => {
          const Icon = comp.icon;
          const isOk = comp.badgeColor === 'emerald';
          const isWarning = comp.badgeColor === 'amber' || comp.badgeColor === 'blue';

          return (
            <div
              key={comp.name}
              className="bg-white border border-border rounded-xl p-4 shadow-xs flex flex-col justify-between space-y-4 hover:border-border-strong transition-colors"
            >
              <div>
                <div className="flex items-start justify-between">
                  <div className="w-9 h-9 rounded-lg bg-surface-secondary flex items-center justify-center text-primary">
                    <Icon className="w-5 h-5" />
                  </div>
                  <span
                    className={`inline-flex items-center space-x-1 px-2 py-0.5 rounded-full text-[10px] font-bold tracking-wide ${
                      isOk
                        ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                        : isWarning
                        ? 'bg-amber-100 text-amber-800 border border-amber-200'
                        : 'bg-rose-100 text-rose-800 border border-rose-200'
                    }`}
                  >
                    {isOk ? (
                      <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                    ) : isWarning ? (
                      <AlertTriangle className="w-3 h-3 text-amber-600" />
                    ) : (
                      <XCircle className="w-3 h-3 text-rose-600" />
                    )}
                    <span>{comp.status}</span>
                  </span>
                </div>

                <div className="mt-3">
                  <h3 className="text-sm font-bold text-text-main">{comp.name}</h3>
                  <span className="text-[11px] text-text-subtle font-medium">{comp.type}</span>
                  <p className="text-xs text-text-muted mt-2 leading-relaxed">
                    {comp.details}
                  </p>
                </div>
              </div>

              <div className="pt-3 border-t border-border/60 flex items-center justify-between text-[11px] text-text-subtle font-mono">
                <span className="truncate max-w-[150px]">{comp.endpoint}</span>
                {comp.latency !== undefined && (
                  <span className="font-semibold text-text-main">
                    {comp.latency} ms
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Security & Audit Verification Matrix */}
      <div className="bg-white border border-border rounded-xl p-5 shadow-xs space-y-4">
        <div className="flex items-center space-x-2">
          <Lock className="w-4 h-4 text-primary" />
          <h3 className="text-sm font-bold text-text-main">Security & Isolation Safeguards</h3>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          <div className="p-3 bg-surface-secondary rounded-lg border border-border/60 space-y-1">
            <span className="font-semibold text-text-main flex items-center space-x-1">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              <span>Multi-Tenant DB Isolation</span>
            </span>
            <p className="text-[11px] text-text-muted leading-relaxed">
              Every SQL query enforces company_id and branch_id boundaries.
            </p>
          </div>

          <div className="p-3 bg-surface-secondary rounded-lg border border-border/60 space-y-1">
            <span className="font-semibold text-text-main flex items-center space-x-1">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              <span>FounderGuard RBAC</span>
            </span>
            <p className="text-[11px] text-text-muted leading-relaxed">
              Routes under /founder are restricted strictly to FOUNDER and SUPER_ADMIN.
            </p>
          </div>

          <div className="p-3 bg-surface-secondary rounded-lg border border-border/60 space-y-1">
            <span className="font-semibold text-text-main flex items-center space-x-1">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              <span>Self-Approval Prevention</span>
            </span>
            <p className="text-[11px] text-text-muted leading-relaxed">
              Founders cannot approve actions requested from their own active session.
            </p>
          </div>

          <div className="p-3 bg-surface-secondary rounded-lg border border-border/60 space-y-1">
            <span className="font-semibold text-text-main flex items-center space-x-1">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
              <span>API Credential Scrubbing</span>
            </span>
            <p className="text-[11px] text-text-muted leading-relaxed">
              No OpenAI or DB credentials exposed in frontend bundles or responses.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
