import React, { useState, useEffect, useCallback } from 'react';
import {
  Coins,
  TrendingUp,
  AlertCircle,
  RefreshCw,
  Zap,
  BarChart3,
  ShieldCheck,
  CheckCircle2,
  Cpu,
  Layers,
  Info,
} from 'lucide-react';
import api from '../../services/api';
import { FounderSubNav } from '../../components/layout/FounderSubNav';
import { safeNumber, safeToFixed, formatCurrencyUSD } from '../../utils/formatters';
import { extractErrorMessage } from '../../utils/errors';

export interface BudgetStatus {
  daily_budget_usd: number | string;
  daily_spent_usd: number | string;
  daily_remaining_usd: number | string;
  monthly_budget_usd: number | string;
  monthly_spent_usd: number | string;
  monthly_remaining_usd: number | string;
  budget_limit_exceeded: boolean;
  total_requests_today: number;
  total_tokens_today: number;
}

export interface AIExecutionSummary {
  id: string;
  agent_id: string;
  tokens_input: number;
  tokens_output: number;
  duration_ms: number;
  estimated_cost?: number | string | null;
  status: string;
  started_at: string;
}

export const AIUsagePage: React.FC = () => {
  const [budget, setBudget] = useState<BudgetStatus | null>(null);
  const [executions, setExecutions] = useState<AIExecutionSummary[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const fetchUsageData = useCallback(async (isRefresh = false) => {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError(null);

    try {
      const [budgetRes, execRes] = await Promise.allSettled([
        api.get<BudgetStatus>('/ai/usage'),
        api.get<AIExecutionSummary[]>('/ai/executions?limit=100'),
      ]);

      if (budgetRes.status === 'fulfilled') {
        setBudget(budgetRes.value.data);
      } else {
        throw new Error(extractErrorMessage(budgetRes.reason, 'Failed to load budget telemetry'));
      }

      if (execRes.status === 'fulfilled') {
        setExecutions(execRes.value.data || []);
      }
    } catch (err: any) {
      setError(extractErrorMessage(err, 'Error fetching AI usage metrics'));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchUsageData();
  }, [fetchUsageData]);

  // Derived calculations from backend data
  const dailySpent = budget ? safeNumber(budget.daily_spent_usd, 0) : 0;
  const dailyBudget = budget ? safeNumber(budget.daily_budget_usd, 0) : 0;
  const dailyPercent = dailyBudget > 0 ? Math.min(100, Math.round((dailySpent / dailyBudget) * 100)) : 0;

  const monthlySpent = budget ? safeNumber(budget.monthly_spent_usd, 0) : 0;
  const monthlyBudget = budget ? safeNumber(budget.monthly_budget_usd, 0) : 0;
  const monthlyPercent = monthlyBudget > 0 ? Math.min(100, Math.round((monthlySpent / monthlyBudget) * 100)) : 0;

  // Aggregate by agent
  const agentUsageMap: Record<
    string,
    { requests: number; tokens: number; totalDurationMs: number }
  > = {};

  executions.forEach((ex) => {
    if (!agentUsageMap[ex.agent_id]) {
      agentUsageMap[ex.agent_id] = { requests: 0, tokens: 0, totalDurationMs: 0 };
    }
    agentUsageMap[ex.agent_id].requests += 1;
    agentUsageMap[ex.agent_id].tokens += (ex.tokens_input || 0) + (ex.tokens_output || 0);
    agentUsageMap[ex.agent_id].totalDurationMs += ex.duration_ms || 0;
  });

  const agentStats = Object.entries(agentUsageMap).map(([agentId, data]) => ({
    agentId,
    requests: data.requests,
    tokens: data.tokens,
    avgDurationMs: data.requests > 0 ? Math.round(data.totalDurationMs / data.requests) : 0,
  }));

  const totalInputTokens = executions.reduce((acc, curr) => acc + (curr.tokens_input || 0), 0);
  const totalOutputTokens = executions.reduce((acc, curr) => acc + (curr.tokens_output || 0), 0);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 border border-emerald-200">
              Cost & Token Telemetry
            </span>
            <span className="text-xs text-text-subtle font-mono">/api/v1/ai/usage</span>
          </div>
          <h1 className="text-2xl font-bold text-text-main mt-1 flex items-center space-x-2">
            <Coins className="w-6 h-6 text-emerald-600" />
            <span>AI Usage & Cost Monitoring</span>
          </h1>
          <p className="text-sm text-text-muted mt-0.5">
            Real-time tracking of OpenAI tokens, API requests, spend limits, and cost guardrails.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={() => fetchUsageData(true)}
            disabled={refreshing}
            className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-border bg-white hover:bg-surface-secondary text-xs font-medium text-text-main transition-colors shadow-2xs"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-text-muted ${refreshing ? 'animate-spin' : ''}`} />
            <span>{refreshing ? 'Updating Telemetry...' : 'Refresh Metrics'}</span>
          </button>
        </div>
      </div>

      {/* Shared Sub-Navigation Bar */}
      <FounderSubNav />

      {/* Error Banner */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 text-xs text-red-800 flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <AlertCircle className="w-4 h-4 text-red-600 flex-shrink-0" />
            <span>{error}</span>
          </div>
          <button
            onClick={() => fetchUsageData()}
            className="text-red-700 font-semibold underline hover:text-red-900"
          >
            Retry
          </button>
        </div>
      )}

      {/* Budget Limit Alert if triggered */}
      {budget?.budget_limit_exceeded && (
        <div className="bg-red-50 border border-red-300 rounded-xl p-4 shadow-xs">
          <div className="flex items-start space-x-3">
            <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
            <div className="space-y-1 text-xs">
              <div className="font-bold text-red-900 text-sm">
                CRITICAL: AI Budget Guardrail Triggered
              </div>
              <p className="text-red-800 leading-relaxed">
                The daily or monthly spending budget has been reached. 
                AI agent executions that invoke external LLM APIs are automatically paused to prevent unexpected cloud billing charges.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* ── Top Metric Cards ─────────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Daily Spend */}
        <div className="bg-white border border-border rounded-xl p-4 shadow-xs">
          <div className="flex items-center justify-between text-xs text-text-subtle font-medium">
            <span>Daily AI Spend</span>
            <Coins className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className="text-2xl font-bold text-text-main">
              {budget ? formatCurrencyUSD(dailySpent, 4) : '--'}
            </span>
            <span className="text-xs text-text-muted">
              {budget ? `/ ${formatCurrencyUSD(dailyBudget, 2)}` : ''}
            </span>
          </div>
          {/* Progress bar */}
          <div className="mt-3">
            <div className="flex justify-between text-[11px] text-text-subtle mb-1">
              <span>{budget ? `${dailyPercent}% consumed` : 'Loading...'}</span>
              <span>
                {budget ? `${formatCurrencyUSD(budget.daily_remaining_usd, 2)} remaining` : '--'}
              </span>
            </div>
            <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
              <div
                className={`h-2 rounded-full transition-all duration-500 ${
                  dailyPercent > 80 ? 'bg-red-500' : dailyPercent > 50 ? 'bg-amber-500' : 'bg-emerald-500'
                }`}
                style={{ width: `${dailyPercent}%` }}
              />
            </div>
          </div>
        </div>

        {/* Monthly Spend */}
        <div className="bg-white border border-border rounded-xl p-4 shadow-xs">
          <div className="flex items-center justify-between text-xs text-text-subtle font-medium">
            <span>Monthly AI Spend</span>
            <TrendingUp className="w-4 h-4 text-blue-500" />
          </div>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className="text-2xl font-bold text-text-main">
              {budget ? formatCurrencyUSD(monthlySpent, 4) : '--'}
            </span>
            <span className="text-xs text-text-muted">
              {budget ? `/ ${formatCurrencyUSD(monthlyBudget, 2)}` : ''}
            </span>
          </div>
          {/* Progress bar */}
          <div className="mt-3">
            <div className="flex justify-between text-[11px] text-text-subtle mb-1">
              <span>{budget ? `${monthlyPercent}% consumed` : 'Loading...'}</span>
              <span>
                {budget ? `${formatCurrencyUSD(budget.monthly_remaining_usd, 2)} remaining` : '--'}
              </span>
            </div>
            <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
              <div
                className={`h-2 rounded-full transition-all duration-500 ${
                  monthlyPercent > 80 ? 'bg-red-500' : monthlyPercent > 50 ? 'bg-amber-500' : 'bg-blue-500'
                }`}
                style={{ width: `${monthlyPercent}%` }}
              />
            </div>
          </div>
        </div>

        {/* Total Tokens Today */}
        <div className="bg-white border border-border rounded-xl p-4 shadow-xs">
          <div className="flex items-center justify-between text-xs text-text-subtle font-medium">
            <span>Tokens Consumed Today</span>
            <Zap className="w-4 h-4 text-purple-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-text-main">
            {budget ? Number(budget.total_tokens_today || 0).toLocaleString() : '--'}
          </div>
          <div className="mt-3 flex items-center space-x-2 text-[11px] text-text-muted">
            <span className="w-2 h-2 rounded-full bg-purple-500" />
            <span>Prompt: {totalInputTokens.toLocaleString()}</span>
            <span className="text-text-subtle">|</span>
            <span>Completion: {totalOutputTokens.toLocaleString()}</span>
          </div>
        </div>

        {/* Total API Requests Today */}
        <div className="bg-white border border-border rounded-xl p-4 shadow-xs">
          <div className="flex items-center justify-between text-xs text-text-subtle font-medium">
            <span>Requests Processed Today</span>
            <Layers className="w-4 h-4 text-indigo-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-text-main">
            {budget ? Number(budget.total_requests_today || 0).toLocaleString() : '--'}
          </div>
          <div className="mt-3 flex items-center space-x-1.5 text-[11px] text-emerald-600 font-medium">
            <CheckCircle2 className="w-3.5 h-3.5" />
            <span>Guardrails Active & Enforced</span>
          </div>
        </div>
      </div>

      {/* ── Agent Breakdown & Model Pricing Grid ─────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Agent Activity Table */}
        <div className="lg:col-span-2 bg-white border border-border rounded-xl p-5 shadow-xs space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <Cpu className="w-4 h-4 text-primary" />
              <h3 className="text-sm font-bold text-text-main">Usage by Specialist Agent</h3>
            </div>
            <span className="text-xs text-text-subtle font-mono">
              Sampled from {executions.length} recent runs
            </span>
          </div>

          {agentStats.length === 0 ? (
            <div className="p-8 text-center text-text-muted text-xs">
              No executions recorded yet. Agent usage data will accumulate as founders converse with specialists.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-border text-text-subtle font-semibold">
                    <th className="pb-2.5">Specialist Agent</th>
                    <th className="pb-2.5">Total Runs</th>
                    <th className="pb-2.5">Tokens Consumed</th>
                    <th className="pb-2.5">Avg Duration</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/60">
                  {agentStats.map((stat) => (
                    <tr key={stat.agentId} className="hover:bg-surface-secondary/50">
                      <td className="py-2.5 font-mono font-semibold text-primary">
                        {stat.agentId}
                      </td>
                      <td className="py-2.5 font-semibold text-text-main">
                        {stat.requests}
                      </td>
                      <td className="py-2.5 text-text-muted">
                        {stat.tokens.toLocaleString()}
                      </td>
                      <td className="py-2.5 text-text-muted">
                        {stat.avgDurationMs} ms
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Model Pricing Reference */}
        <div className="bg-white border border-border rounded-xl p-5 shadow-xs space-y-4">
          <div className="flex items-center space-x-2">
            <BarChart3 className="w-4 h-4 text-primary" />
            <h3 className="text-sm font-bold text-text-main">LLM Model Rates</h3>
          </div>
          <p className="text-xs text-text-muted">
            Indicative reference rates from OpenAI API docs (per 1M input / 1M output tokens):
          </p>

          <div className="space-y-3 text-xs">
            <div className="p-3 bg-surface-secondary rounded-lg border border-border/60 space-y-1">
              <div className="flex justify-between font-bold text-text-main">
                <span>GPT-4o (Default)</span>
                <span className="text-primary font-mono">$2.50 / $10.00</span>
              </div>
              <p className="text-[11px] text-text-subtle">
                Primary conversational agent for HR, CRM, and Project management.
              </p>
            </div>

            <div className="p-3 bg-surface-secondary rounded-lg border border-border/60 space-y-1">
              <div className="flex justify-between font-bold text-text-main">
                <span>GPT-4o-mini (Lightweight)</span>
                <span className="text-emerald-700 font-mono">$0.15 / $0.60</span>
              </div>
              <p className="text-[11px] text-text-subtle">
                Used for tool schema validation, query extraction, and summaries.
              </p>
            </div>

            <div className="p-3 bg-surface-secondary rounded-lg border border-border/60 space-y-1">
              <div className="flex justify-between font-bold text-text-main">
                <span>o3-mini (Reasoning)</span>
                <span className="text-purple-700 font-mono">$1.10 / $4.40</span>
              </div>
              <p className="text-[11px] text-text-subtle">
                Specialized orchestrator for multi-domain planning and analytics.
              </p>
            </div>
          </div>

          <div className="text-[11px] text-text-subtle italic">
            * Note: Live charges are billed directly by OpenAI. If pricing is unlisted or custom, backend records 'Cost unavailable'.
          </div>
        </div>
      </div>

      {/* ── Policy & Guardrails Summary ───────────────────────────────────────── */}
      <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 text-xs text-slate-700 space-y-2">
        <div className="flex items-center space-x-2 font-bold text-slate-900">
          <ShieldCheck className="w-4 h-4 text-emerald-600" />
          <span>Server-Side Budget & Governance Policy (App.AI.BudgetService)</span>
        </div>
        <p className="leading-relaxed">
          The budget limits are verified on every single LLM call through <code className="bg-slate-200 px-1 py-0.5 rounded font-mono">BudgetService.check_budget()</code>.
          If the daily threshold of <span className="font-semibold">{budget ? formatCurrencyUSD(dailyBudget, 2) : 'configured daily cap'}</span> or monthly threshold of <span className="font-semibold">{budget ? formatCurrencyUSD(monthlyBudget, 2) : 'configured monthly cap'}</span> is reached,
          the system raises <code className="bg-slate-200 px-1 py-0.5 rounded font-mono">AIException(429, 'BUDGET_EXCEEDED')</code>, halting downstream token consumption.
        </p>
      </div>
    </div>
  );
};
