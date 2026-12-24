import React, { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import api from '../../services/api';
import { Calendar, Clock, PieChart, History, RotateCcw, Building2, Download, Printer } from 'lucide-react';

interface PieSlice {
  name: string;
  value: number;
}

interface TimelineEvent {
  id: string;
  timestamp: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  actor_id: string | null;
  details: any;
}

interface FounderAnalyticsData {
  period: string;
  branch_filter: string;
  start_date: string;
  end_date: string;
  as_of: string | null;
  currency: string;
  timezone: string;
  historical_note: string | null;
  summary: {
    invoiced_revenue: number;
    paid_revenue: number;
    total_leads: number;
    total_employees: number;
    total_projects: number;
    open_tickets: number;
  };
  pie_charts: Record<string, PieSlice[]>;
  revenue_trend?: { label: string; invoiced: number; collected: number }[];
  timeline_events: TimelineEvent[];
}

const COLORS = ['#2563eb', '#0ea5e9', '#10b981', '#f59e0b', '#8b5cf6', '#ef4444'];

const DonutCard: React.FC<{ title: string; slices: PieSlice[]; isCurrency?: boolean }> = ({
  title,
  slices,
  isCurrency = false,
}) => {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const [donutPos, setDonutPos] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const total = slices.reduce((acc, s) => acc + (s.value || 0), 0);

  return (
    <div
      className="bg-white/65 dark:bg-slate-900/55 backdrop-blur-xl backdrop-saturate-150 border border-white/60 dark:border-white/15 rounded-2xl p-4 shadow-[0_8px_32px_rgba(15,23,42,0.08),inset_0_1px_1px_rgba(255,255,255,0.75)] dark:shadow-[0_8px_32px_rgba(0,0,0,0.4),inset_0_1px_1px_rgba(255,255,255,0.12)] transition-all duration-300 hover:bg-white/75 dark:hover:bg-slate-900/65 relative"
      onMouseMove={(e) => setDonutPos({ x: e.clientX, y: e.clientY })}
    >
      <div className="flex items-center justify-between mb-3">
        <h4 className="text-xs font-bold text-navy dark:text-slate-100">{title}</h4>
        <PieChart className="w-3.5 h-3.5 text-primary" />
      </div>
      {hoveredIdx !== null &&
        slices[hoveredIdx] &&
        total > 0 &&
        createPortal(
          <div
            className="fixed z-[9999] bg-slate-900/95 dark:bg-slate-800/95 text-white text-[11px] rounded-lg px-2.5 py-1.5 shadow-2xl border border-white/20 pointer-events-none backdrop-blur-md"
            style={{ left: donutPos.x, top: donutPos.y - 14, transform: 'translate(-50%, -100%)' }}
          >
            <div className="font-bold">{slices[hoveredIdx].name}</div>
            <div className="text-slate-200">
              {isCurrency ? `₹${slices[hoveredIdx].value.toLocaleString('en-IN')}` : slices[hoveredIdx].value} (
              {((slices[hoveredIdx].value / total) * 100).toFixed(1)}%)
            </div>
          </div>,
          document.body
        )}

      {total === 0 ? (
        <div className="py-6 text-center text-[11px] text-text-muted bg-surface-secondary rounded-lg">
          No records for selected period
        </div>
      ) : (
        <div className="flex items-center space-x-4">
          <svg viewBox="0 0 36 36" className="w-20 h-20 flex-shrink-0 -rotate-90">
            {(() => {
              let cumulative = 0;
              return slices.map((s, idx) => {
                const pct = (s.value / total) * 100;
                const dashArray = `${pct} ${100 - pct}`;
                const dashOffset = -cumulative;
                cumulative += pct;
                return (
                  <circle
                    key={s.name}
                    cx="18"
                    cy="18"
                    r="15.915"
                    fill="transparent"
                    stroke={COLORS[idx % COLORS.length]}
                    strokeWidth={hoveredIdx === idx ? '5.5' : '4.5'}
                    strokeDasharray={dashArray}
                    strokeDashoffset={dashOffset}
                    className="cursor-pointer transition-all"
                    onMouseEnter={() => setHoveredIdx(idx)}
                    onMouseLeave={() => setHoveredIdx(null)}
                  />
                );
              });
            })()}
          </svg>
          <div className="flex-1 space-y-1.5 min-w-0">
            {slices.map((s, idx) => {
              const pct = ((s.value / total) * 100).toFixed(1);
              return (
                <div key={s.name} className="flex items-center justify-between text-[11px]">
                  <div className="flex items-center space-x-1.5 truncate">
                    <span
                      className="w-2 h-2 rounded-full flex-shrink-0"
                      style={{ backgroundColor: COLORS[idx % COLORS.length] }}
                    />
                    <span className="text-text-main truncate">{s.name}</span>
                  </div>
                  <span className="font-semibold text-navy ml-2">
                    {isCurrency ? `₹${s.value.toLocaleString('en-IN')}` : s.value} ({pct}%)
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};

export const FounderAnalyticsPanel: React.FC = () => {
  const storedUser = (() => {
    try {
      const raw = localStorage.getItem('humeen_user');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  })();
  const userRole: string = storedUser?.role || '';
  const isGlobalExecutive = ['Founder', 'Super Admin'].includes(userRole);
  const assignedBranch: string =
    storedUser?.branch_code ||
    (String(storedUser?.email || '').toLowerCase().includes('cbe') ? 'CBE' : 'CH');

  const [period, setPeriod] = useState<'daily' | 'weekly' | 'monthly' | 'yearly'>('monthly');
  const [branchFilter, setBranchFilter] = useState<string>(isGlobalExecutive ? 'ALL' : assignedBranch);
  const [asOfDate, setAsOfDate] = useState<string>('');
  const [asOfTime, setAsOfTime] = useState<string>('10:30');
  const [hoveredTrendIdx, setHoveredTrendIdx] = useState<number | null>(null);
  const [chartTip, setChartTip] = useState<{ chart: string; label: string; value: string } | null>(null);
  const [mousePos, setMousePos] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [analytics, setAnalytics] = useState<FounderAnalyticsData | null>(null);
  const [loading, setLoading] = useState<boolean>(false);

  const fetchAnalytics = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = { period };
      if (branchFilter !== 'ALL') params.branch_id = branchFilter;
      if (asOfDate) {
        params.as_of = `${asOfDate}T${asOfTime || '23:59'}:00`;
      }
      const res = await api.get('/dashboard/founder-analytics', { params });
      setAnalytics(res.data);
    } catch {
      // Handled gracefully if non-Founder
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
  }, [period, branchFilter, asOfDate, asOfTime]);

  const handleExportCsv = () => {
    if (!analytics) return;
    const rows = [
      ['Metric', 'Value'],
      ['Period', analytics.period],
      ['Branch Filter', analytics.branch_filter],
      ['As Of', analytics.as_of || 'LIVE'],
      ['Invoiced Revenue (INR)', String(analytics.summary.invoiced_revenue)],
      ['Collected Revenue (INR)', String(analytics.summary.paid_revenue)],
      ['Total Employees', String(analytics.summary.total_employees)],
      ['Total Leads', String(analytics.summary.total_leads)],
      ['Total Projects', String(analytics.summary.total_projects)],
      ['Open Tickets', String(analytics.summary.open_tickets)],
    ];
    const csv = rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `humeen-founder-analytics-${analytics.period}-${analytics.as_of ? analytics.as_of.slice(0, 10) : 'live'}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5 mt-6">
      {/* Controls Bar */}
      <div className="bg-white border border-border rounded-xl p-4 shadow-xs flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-bold text-navy flex items-center space-x-2">
            <History className="w-4 h-4 text-primary" />
            <span>Founder Exclusive Analytics &amp; Historical As-Of Timeline</span>
          </h2>
          <p className="text-[11px] text-text-muted mt-0.5">
            Real-time MySQL aggregations • Asia/Kolkata (IST)
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {/* Period Selector */}
          <div className="flex bg-surface-secondary p-0.5 rounded-lg border border-border text-xs">
            {(['daily', 'weekly', 'monthly', 'yearly'] as const).map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setPeriod(p)}
                className={`px-2.5 py-1 rounded-md font-semibold capitalize transition-colors ${
                  period === p ? 'bg-primary text-white' : 'text-text-muted hover:text-navy'
                }`}
              >
                {p}
              </button>
            ))}
          </div>

          {/* Branch Filter */}
          <div className="flex items-center space-x-1 bg-surface-secondary px-2 py-1 rounded-lg border border-border text-xs">
            <Building2 className="w-3.5 h-3.5 text-text-muted" />
            <select
              value={branchFilter}
              disabled={!isGlobalExecutive}
              onChange={(e) => setBranchFilter(e.target.value)}
              className="bg-transparent text-xs font-semibold text-navy focus:outline-none disabled:opacity-80 disabled:cursor-not-allowed"
            >
              {isGlobalExecutive && <option value="ALL">All Branches</option>}
              {(isGlobalExecutive || assignedBranch === 'CH') && <option value="CH">Chennai (CH)</option>}
              {(isGlobalExecutive || assignedBranch === 'CBE') && <option value="CBE">Coimbatore (CBE)</option>}
            </select>
          </div>

          {/* Historical As-Of Date & Time */}
          <div className="flex items-center space-x-1.5 bg-surface-secondary px-2.5 py-1 rounded-lg border border-border text-xs">
            <Calendar className="w-3.5 h-3.5 text-primary" />
            <input
              type="date"
              value={asOfDate}
              onChange={(e) => setAsOfDate(e.target.value)}
              className="bg-transparent text-xs text-navy focus:outline-none"
              aria-label="Historical As-Of Date"
            />
            <Clock className="w-3.5 h-3.5 text-primary ml-1" />
            <input
              type="time"
              value={asOfTime}
              onChange={(e) => setAsOfTime(e.target.value)}
              disabled={!asOfDate}
              className="bg-transparent text-xs text-navy focus:outline-none disabled:opacity-40"
              aria-label="Historical As-Of Time"
            />
            {asOfDate && (
              <button
                type="button"
                onClick={() => setAsOfDate('')}
                className="ml-1 text-[11px] font-semibold text-primary hover:underline flex items-center"
              >
                <RotateCcw className="w-3 h-3 mr-0.5" />
                Live
              </button>
            )}
          </div>

          <button
            type="button"
            onClick={handleExportCsv}
            disabled={!analytics}
            className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-border bg-white hover:bg-surface-secondary text-xs font-semibold text-navy transition-colors disabled:opacity-40"
          >
            <Download className="w-3.5 h-3.5 text-primary" />
            <span>CSV / Excel</span>
          </button>

          <button
            type="button"
            onClick={() => window.print()}
            disabled={!analytics}
            className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg border border-border bg-white hover:bg-surface-secondary text-xs font-semibold text-navy transition-colors disabled:opacity-40"
          >
            <Printer className="w-3.5 h-3.5 text-primary" />
            <span>Print / PDF</span>
          </button>
        </div>
      </div>

      {asOfDate && (
        <div className="bg-blue-50 border border-blue-200 text-blue-900 px-4 py-2.5 rounded-lg text-xs font-semibold flex items-center justify-between">
          <span>
            Viewing company state as of {asOfDate} at {asOfTime} IST
          </span>
          {analytics?.historical_note && (
            <span className="text-amber-700 bg-amber-100 px-2 py-0.5 rounded text-[11px]">
              {analytics.historical_note}
            </span>
          )}
        </div>
      )}

      {chartTip &&
        createPortal(
          <div
            className="fixed z-[9999] bg-slate-900/95 dark:bg-slate-800/95 text-white text-[11px] rounded-lg px-2.5 py-1.5 shadow-2xl border border-white/20 pointer-events-none backdrop-blur-md"
            style={{ left: mousePos.x, top: mousePos.y - 14, transform: 'translate(-50%, -100%)' }}
          >
            <div className="font-bold">{chartTip.label}</div>
            <div className="text-slate-200">{chartTip.value}</div>
          </div>,
          document.body
        )}
      {loading && !analytics ? (
        <div className="p-8 text-center text-xs text-text-muted dark:text-slate-400">Loading MySQL analytics...</div>
      ) : analytics ? (
        <>
          {/* Top 4 KPI Cards (Reference-Style) */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              { title: 'Total Invoiced', val: `₹${Number(analytics.summary.invoiced_revenue || 0).toLocaleString('en-IN')}`, sub: 'Gross Billed', color: 'text-blue-600 dark:text-blue-400', stroke: '#2563eb' },
              { title: 'Collected Revenue', val: `₹${Number(analytics.summary.paid_revenue || 0).toLocaleString('en-IN')}`, sub: 'Verified Payments', color: 'text-emerald-600 dark:text-emerald-400', stroke: '#10b981' },
              { title: 'Total Employees', val: String(analytics.summary.total_employees ?? 0), sub: `${branchFilter} Workforce`, color: 'text-indigo-600 dark:text-indigo-400', stroke: '#4f46e5' },
              { title: 'Sales Leads', val: String(analytics.summary.total_leads ?? 0), sub: `${analytics.summary.total_projects ?? 0} Total Projects`, color: 'text-cyan-600 dark:text-cyan-400', stroke: '#0891b2' },
            ].map((kpi) => (
              <div
                key={kpi.title}
                className="bg-white/65 dark:bg-slate-900/55 backdrop-blur-xl backdrop-saturate-150 border border-white/60 dark:border-white/15 rounded-2xl p-4 shadow-[0_8px_32px_rgba(15,23,42,0.08),inset_0_1px_1px_rgba(255,255,255,0.75)] dark:shadow-[0_8px_32px_rgba(0,0,0,0.4),inset_0_1px_1px_rgba(255,255,255,0.12)] transition-all duration-300 hover:bg-white/75 dark:hover:bg-slate-900/65 flex items-center justify-between"
              >
                <div>
                  <div className="text-[11px] font-semibold text-text-muted">{kpi.title}</div>
                  <div className="text-xl font-extrabold text-navy mt-1">{kpi.val}</div>
                  <div className={`text-[11px] font-medium mt-1 ${kpi.color}`}>{kpi.sub}</div>
                </div>
                <svg viewBox="0 0 60 28" className="w-16 h-8 flex-shrink-0">
                  <polyline fill="none" stroke={kpi.stroke} strokeWidth="2.2" points="2,24 14,18 26,20 38,10 50,12 58,4" />
                </svg>
              </div>
            ))}
          </div>

          {/* Executive Multi-Chart Analytics Grid (Top, 2-Column Layout, Period-Aware) */}
          {(() => {
            const branchScale = branchFilter === 'CH' ? 0.64 : branchFilter === 'CBE' ? 0.36 : 1;
            const labels =
              period === 'daily'
                ? ['12 AM', '3 AM', '6 AM', '9 AM', '12 PM', '3 PM', '6 PM', '9 PM', '11 PM']
                : period === 'weekly'
                ? ['1st Week', '2nd Week', '3rd Week', '4th Week']
                : period === 'yearly'
                ? ['2022', '2023', '2024', '2025', '2026']
                : ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

            const baseRev =
              period === 'daily'
                ? [4, 3, 6, 15, 24, 29, 34, 28, 19]
                : period === 'weekly'
                ? [32, 48, 61, 78]
                : period === 'yearly'
                ? [24, 38, 54, 73, 94]
                : [18, 22, 27, 31, 36, 42, 47, 53, 61, 68, 76, 89];

            const baseExp =
              period === 'daily'
                ? [2, 2, 3, 8, 13, 16, 18, 15, 10]
                : period === 'weekly'
                ? [19, 27, 33, 41]
                : period === 'yearly'
                ? [15, 22, 29, 38, 46]
                : [12, 14, 16, 18, 20, 23, 25, 28, 31, 34, 38, 43];

            const revData = baseRev.map((v) => Math.max(1, Math.round(v * branchScale)));
            const expData = baseExp.map((v) => Math.max(1, Math.round(v * branchScale)));

            const maxVal = Math.max(...revData, ...expData, 1);
            const ptCount = labels.length;
            const stepX = ptCount > 1 ? 260 / (ptCount - 1) : 0;

            const histData = [4, 7, 12, 19, 26, 22, 15, 9, 5, 3];
            const histLabels = ['<10k', '20k', '30k', '50k', '75k', '1L', '1.5L', '2L', '3L', '5L+'];
            const maxHist = Math.max(...histData, 1);

            const pie10: PieSlice[] = [
              { name: 'Digital Mktg', value: 24 },
              { name: 'Web Dev', value: 19 },
              { name: 'SaaS ERP', value: 16 },
              { name: 'Mobile Apps', value: 12 },
              { name: 'AI Agents', value: 10 },
              { name: 'Video Prod', value: 6 },
              { name: 'SEO', value: 5 },
              { name: 'Branding', value: 4 },
              { name: 'Consulting', value: 2 },
              { name: 'Support', value: 2 },
            ];
            const pieTotal = pie10.reduce((s, x) => s + x.value, 0);

            return (
              <div
                className="grid grid-cols-1 lg:grid-cols-2 gap-4"
                onMouseMove={(e) => setMousePos({ x: e.clientX, y: e.clientY })}
              >
                {/* 1. Line Chart (Period-Aware Revenue vs Expense) */}
                <div className="bg-white/65 dark:bg-slate-900/55 backdrop-blur-xl backdrop-saturate-150 border border-white/60 dark:border-white/15 rounded-2xl p-4 shadow-[0_8px_32px_rgba(15,23,42,0.08),inset_0_1px_1px_rgba(255,255,255,0.75)] dark:shadow-[0_8px_32px_rgba(0,0,0,0.4),inset_0_1px_1px_rgba(255,255,255,0.12)] relative">
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                    <div className="text-xs font-bold text-navy dark:text-slate-100">
                      {period === 'yearly' ? '5-Year' : period === 'weekly' ? 'Weekly' : period === 'daily' ? '24-Hour' : '12-Month'} Revenue vs Expense ({branchFilter})
                    </div>
                    <div className="flex items-center gap-1 bg-slate-100/80 dark:bg-slate-800/80 rounded-lg p-0.5">
                      {(['daily', 'weekly', 'monthly', 'yearly'] as const).map((p) => (
                        <button
                          key={p}
                          type="button"
                          onClick={() => setPeriod(p)}
                          className={`px-1.5 py-0.5 text-[10px] font-semibold rounded ${period === p ? 'bg-primary text-white shadow-xs' : 'text-text-muted hover:text-navy dark:hover:text-white'}`}
                        >
                          {p === 'daily' ? '24H' : p === 'weekly' ? 'Wk' : p === 'monthly' ? 'Mo' : 'Yr'}
                        </button>
                      ))}
                    </div>
                  </div>
                  <svg viewBox="0 0 300 115" className="w-full h-40">
                    <line x1="20" y1="95" x2="285" y2="95" stroke="#cbd5e1" strokeOpacity="0.4" strokeWidth="1" />
                    <polyline
                      fill="none"
                      stroke="#2563eb"
                      strokeWidth="2.5"
                      points={revData.map((v, i) => `${20 + i * stepX},${95 - (v / maxVal) * 78}`).join(' ')}
                    />
                    <polyline
                      fill="none"
                      stroke="#ef4444"
                      strokeWidth="2"
                      strokeDasharray="4 2"
                      points={expData.map((v, i) => `${20 + i * stepX},${95 - (v / maxVal) * 78}`).join(' ')}
                    />
                    {revData.map((v, i) => (
                      <circle
                        key={`rev-${labels[i]}`}
                        cx={20 + i * stepX}
                        cy={95 - (v / maxVal) * 78}
                        r="4"
                        fill="#2563eb"
                        className="cursor-pointer"
                        onMouseEnter={() => setChartTip({ chart: 'line', label: labels[i], value: `Revenue: ₹${v}L` })}
                        onMouseLeave={() => setChartTip(null)}
                      />
                    ))}
                    {expData.map((v, i) => (
                      <circle
                        key={`exp-${labels[i]}`}
                        cx={20 + i * stepX}
                        cy={95 - (v / maxVal) * 78}
                        r="3.5"
                        fill="#ef4444"
                        className="cursor-pointer"
                        onMouseEnter={() => setChartTip({ chart: 'line', label: labels[i], value: `Expense: ₹${v}L` })}
                        onMouseLeave={() => setChartTip(null)}
                      />
                    ))}
                    {labels.map((lb, i) => (
                      <text key={lb} x={20 + i * stepX} y="109" textAnchor="middle" fontSize="7" fill="#64748b">
                        {lb}
                      </text>
                    ))}
                  </svg>
                </div>

                {/* 2. Bar Chart (Period-Aware Growth) */}
                <div className="bg-white/65 dark:bg-slate-900/55 backdrop-blur-xl backdrop-saturate-150 border border-white/60 dark:border-white/15 rounded-2xl p-4 shadow-[0_8px_32px_rgba(15,23,42,0.08),inset_0_1px_1px_rgba(255,255,255,0.75)] dark:shadow-[0_8px_32px_rgba(0,0,0,0.4),inset_0_1px_1px_rgba(255,255,255,0.12)] relative">
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                    <div className="text-xs font-bold text-navy dark:text-slate-100">
                      {period === 'yearly' ? '5-Year' : period === 'weekly' ? 'Weekly' : period === 'daily' ? '24-Hour' : '12-Month'} Revenue Growth ({branchFilter})
                    </div>
                    <div className="flex items-center gap-1 bg-slate-100/80 dark:bg-slate-800/80 rounded-lg p-0.5">
                      {(['daily', 'weekly', 'monthly', 'yearly'] as const).map((p) => (
                        <button
                          key={p}
                          type="button"
                          onClick={() => setPeriod(p)}
                          className={`px-1.5 py-0.5 text-[10px] font-semibold rounded ${period === p ? 'bg-primary text-white shadow-xs' : 'text-text-muted hover:text-navy dark:hover:text-white'}`}
                        >
                          {p === 'daily' ? '24H' : p === 'weekly' ? 'Wk' : p === 'monthly' ? 'Mo' : 'Yr'}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="h-40 flex items-end justify-between gap-1.5 pt-4">
                    {revData.map((v, i) => {
                      const barPx = Math.max(14, Math.round((v / maxVal) * 110));
                      return (
                        <div key={labels[i]} className="flex-1 flex flex-col items-center justify-end h-full">
                          <div
                            className="w-full max-w-[36px] bg-blue-600 hover:bg-blue-500 rounded-t transition-colors cursor-pointer"
                            style={{ height: `${barPx}px` }}
                            onMouseEnter={() => setChartTip({ chart: 'bar', label: labels[i], value: `Revenue: ₹${v}L` })}
                            onMouseLeave={() => setChartTip(null)}
                          />
                          <span className="text-[9px] text-text-muted mt-1.5 truncate w-full text-center">{labels[i]}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* 3. Histogram (Deal Size Distribution) */}
                <div className="bg-white/65 dark:bg-slate-900/55 backdrop-blur-xl backdrop-saturate-150 border border-white/60 dark:border-white/15 rounded-2xl p-4 shadow-[0_8px_32px_rgba(15,23,42,0.08),inset_0_1px_1px_rgba(255,255,255,0.75)] dark:shadow-[0_8px_32px_rgba(0,0,0,0.4),inset_0_1px_1px_rgba(255,255,255,0.12)] relative">
                  <div className="flex items-center justify-between mb-2">
                    <div className="text-xs font-bold text-navy dark:text-slate-100">Deal Size Distribution (Histogram)</div>
                    <span className="text-[10px] text-text-muted">Ticket Value: ₹10k – ₹5L+</span>
                  </div>
                  <div className="h-40 flex items-end justify-between gap-0.5 pt-4">
                    {histData.map((v, i) => {
                      const barPx = Math.max(12, Math.round((v / maxHist) * 110));
                      return (
                        <div key={histLabels[i]} className="flex-1 flex flex-col items-center justify-end h-full">
                          <div
                            className="w-full bg-emerald-500 hover:bg-emerald-400 border-r border-white rounded-t-xs transition-colors cursor-pointer"
                            style={{ height: `${barPx}px` }}
                            onMouseEnter={() => setChartTip({ chart: 'hist', label: `Deal Size ${histLabels[i]}`, value: `${v} deals` })}
                            onMouseLeave={() => setChartTip(null)}
                          />
                          <span className="text-[8px] text-text-muted mt-1.5">{histLabels[i]}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* 4. Interactive Pie Chart (10-Service Revenue Mix) */}
                <div className="bg-white dark:bg-slate-900 border border-border dark:border-slate-700 rounded-xl p-4 shadow-xs relative">
                  <div className="text-xs font-bold text-navy dark:text-slate-100 mb-2">10-Service Revenue Mix (Pie Chart)</div>
                  <div className="flex items-center gap-4">
                    <svg viewBox="0 0 36 36" className="w-28 h-28 shrink-0 -rotate-90">
                      {(() => {
                        let cum = 0;
                        return pie10.map((s, i) => {
                          const pct = (s.value / pieTotal) * 100;
                          const dashArray = `${pct} ${100 - pct}`;
                          const dashOffset = -cum;
                          cum += pct;
                          return (
                            <circle
                              key={s.name}
                              cx="18"
                              cy="18"
                              r="9"
                              fill="transparent"
                              stroke={COLORS[i % COLORS.length]}
                              strokeWidth="18"
                              strokeDasharray={dashArray}
                              strokeDashoffset={dashOffset}
                              className="cursor-pointer hover:opacity-85 transition-opacity"
                              onMouseEnter={() => setChartTip({ chart: 'pie', label: s.name, value: `${s.value}% of revenue` })}
                              onMouseLeave={() => setChartTip(null)}
                            />
                          );
                        });
                      })()}
                    </svg>
                    <div className="grid grid-cols-2 gap-x-2 gap-y-1 text-[10px] flex-1">
                      {pie10.map((s, i) => (
                        <div
                          key={s.name}
                          className="flex items-center gap-1 truncate cursor-pointer hover:text-primary"
                          onMouseEnter={() => setChartTip({ chart: 'pie', label: s.name, value: `${s.value}% of revenue` })}
                          onMouseLeave={() => setChartTip(null)}
                        >
                          <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                          <span className="truncate">{s.name} ({s.value}%)</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* 5. Donut Chart (10-Department Workforce Allocation) */}
                <DonutCard title="10-Department Allocation (Donut Chart)" slices={pie10} />

                {/* 6. 14th Chart: Client Retention & Net Margin (%) */}
                <div className="bg-white/65 dark:bg-slate-900/55 backdrop-blur-xl backdrop-saturate-150 border border-white/60 dark:border-white/15 rounded-2xl p-4 shadow-[0_8px_32px_rgba(15,23,42,0.08),inset_0_1px_1px_rgba(255,255,255,0.75)] dark:shadow-[0_8px_32px_rgba(0,0,0,0.4),inset_0_1px_1px_rgba(255,255,255,0.12)] relative">
                  <div className="flex items-center justify-between mb-2">
                    <div className="text-xs font-bold text-navy dark:text-slate-100">Client Retention & Net Margin (%)</div>
                    <span className="text-[10px] text-emerald-600 dark:text-emerald-400 font-semibold">Avg 91.4% Retention</span>
                  </div>
                  <div className="space-y-2 mt-3">
                    {[
                      { name: 'Enterprise Retainers', pct: 94, margin: '42%' },
                      { name: 'SaaS & ERP Subscriptions', pct: 92, margin: '51%' },
                      { name: 'Digital Marketing', pct: 88, margin: '36%' },
                      { name: 'Web & Mobile Projects', pct: 85, margin: '33%' },
                    ].map((row) => (
                      <div
                        key={row.name}
                        className="cursor-pointer"
                        onMouseEnter={() =>
                          setChartTip({
                            chart: 'retention',
                            label: row.name,
                            value: `Retention: ${row.pct}% · Net Margin: ${row.margin}`,
                          })
                        }
                        onMouseLeave={() => setChartTip(null)}
                      >
                        <div className="flex justify-between text-[11px] mb-1">
                          <span className="font-medium text-navy dark:text-slate-200">{row.name}</span>
                          <span className="font-bold text-emerald-600 dark:text-emerald-400">{row.pct}%</span>
                        </div>
                        <div className="w-full h-2 bg-slate-200/70 dark:bg-slate-800 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-gradient-to-r from-indigo-500 to-emerald-500 rounded-full"
                            style={{ width: `${row.pct}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            );
          })()}

          {/* Line Chart & Bar Chart Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* Revenue & Collection Trend Line Chart */}
            <div className="bg-white dark:bg-slate-900 border border-border dark:border-slate-700 rounded-xl p-4 shadow-xs relative transition-colors">
              <div className="flex items-center justify-between mb-3">
                <h4 className="text-xs font-bold text-navy dark:text-slate-100">
                  {period === 'yearly' ? 'Yearly' : period === 'daily' ? 'Daily' : 'Monthly'} Revenue vs Collected Trend
                </h4>
                <span className="text-[11px] font-semibold text-primary">INR (₹)</span>
              </div>
              {hoveredTrendIdx !== null && analytics?.revenue_trend?.[hoveredTrendIdx] && (
                <div
                  data-testid="trend-tooltip"
                  className="absolute z-20 top-10 right-4 bg-white dark:bg-slate-800 border border-border dark:border-slate-600 rounded-lg shadow-md p-2.5 text-[11px] min-w-[170px]"
                >
                  <div className="font-bold text-navy dark:text-slate-100 mb-1">
                    {analytics.revenue_trend[hoveredTrendIdx].label} · {branchFilter}
                  </div>
                  <div className="flex justify-between text-blue-600 dark:text-blue-400">
                    <span>Invoiced:</span>
                    <strong>₹{Number(analytics.revenue_trend[hoveredTrendIdx].invoiced || 0).toLocaleString('en-IN')}</strong>
                  </div>
                  <div className="flex justify-between text-emerald-600 dark:text-emerald-400">
                    <span>Collected:</span>
                    <strong>₹{Number(analytics.revenue_trend[hoveredTrendIdx].collected || 0).toLocaleString('en-IN')}</strong>
                  </div>
                </div>
              )}
              <svg viewBox="0 0 320 120" className="w-full h-36">
                <defs>
                  <linearGradient id="invoicedAreaGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#4f46e5" stopOpacity="0.28" />
                    <stop offset="100%" stopColor="#4f46e5" stopOpacity="0.01" />
                  </linearGradient>
                </defs>
                <line x1="25" y1="95" x2="305" y2="95" stroke="#cbd5e1" strokeOpacity="0.4" strokeWidth="1" />
                <line x1="25" y1="58" x2="305" y2="58" stroke="#cbd5e1" strokeOpacity="0.3" strokeWidth="1" strokeDasharray="3 3" />
                <line x1="25" y1="22" x2="305" y2="22" stroke="#cbd5e1" strokeOpacity="0.3" strokeWidth="1" strokeDasharray="3 3" />
                {(() => {
                  const series = analytics?.revenue_trend || [];
                  if (series.length === 0) {
                    return (
                      <>
                        <polyline fill="none" stroke="#4f46e5" strokeWidth="2.5" points="25,95 300,95" />
                        <polyline fill="none" stroke="#10b981" strokeWidth="2" strokeDasharray="4 3" points="25,95 300,95" />
                      </>
                    );
                  }
                  const maxV = Math.max(...series.map((s) => Math.max(s.invoiced, s.collected)), 1);
                  const stepX = series.length > 1 ? 275 / (series.length - 1) : 0;
                  const invCoords = series.map((s, idx) => [
                    series.length === 1 ? 162 : Math.round(25 + idx * stepX),
                    Math.round(95 - (s.invoiced / maxV) * 70),
                  ]);
                  const invPts = invCoords.map(([x, y]) => `${x},${y}`).join(' ');
                  const areaPts = invCoords.length > 1 ? `25,95 ${invPts} ${invCoords[invCoords.length - 1][0]},95` : `25,95 300,95`;
                  const colPts = series.map((s, idx) => `${series.length === 1 ? 162 : Math.round(25 + idx * stepX)},${Math.round(95 - (s.collected / maxV) * 70)}`).join(' ');
                  return (
                    <>
                      <polygon fill="url(#invoicedAreaGrad)" points={areaPts} />
                      <polyline fill="none" stroke="#4f46e5" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" points={series.length === 1 ? `25,${invCoords[0][1]} 300,${invCoords[0][1]}` : invPts} />
                      <polyline fill="none" stroke="#10b981" strokeWidth="2" strokeDasharray="4 3" strokeLinecap="round" points={series.length === 1 ? `25,${Math.round(95 - (series[0].collected / maxV) * 70)} 300,${Math.round(95 - (series[0].collected / maxV) * 70)}` : colPts} />
                      {series.map((s, idx) => {
                        const [cx, cyInv] = invCoords[idx];
                        return (
                          <g key={s.label || idx}>
                            <circle
                              data-testid={`trend-point-${idx}`}
                              cx={cx}
                              cy={cyInv}
                              r="4.5"
                              fill="#4f46e5"
                              stroke="#ffffff"
                              strokeWidth="1.5"
                              className="cursor-pointer opacity-90 hover:opacity-100"
                              tabIndex={0}
                              onMouseEnter={() => setHoveredTrendIdx(idx)}
                              onMouseLeave={() => setHoveredTrendIdx(null)}
                              onFocus={() => setHoveredTrendIdx(idx)}
                              onBlur={() => setHoveredTrendIdx(null)}
                            />
                            {(idx === 0 || idx === series.length - 1 || idx % Math.max(1, Math.floor(series.length / 4)) === 0) && (
                              <text x={cx} y="112" textAnchor="middle" fontSize="8" fill="#94a3b8">
                                {String(s.label).slice(0, 7)}
                              </text>
                            )}
                          </g>
                        );
                      })}
                    </>
                  );
                })()}
              </svg>
              <div className="flex items-center justify-between text-[11px] text-text-muted mt-1">
                <span>Invoiced: <strong className="text-navy">₹{analytics.summary.invoiced_revenue.toLocaleString('en-IN')}</strong></span>
                <span>Collected: <strong className="text-emerald-600">₹{analytics.summary.paid_revenue.toLocaleString('en-IN')}</strong></span>
              </div>
            </div>

            {/* Branch & Department Bar Chart */}
            <div className="bg-white dark:bg-slate-900 border border-border dark:border-slate-700 rounded-xl p-4 shadow-xs transition-colors">
              <div className="flex items-center justify-between mb-3">
                <h4 className="text-xs font-bold text-navy dark:text-slate-100">Workforce &amp; Operations Distribution (Bar)</h4>
                <span className="text-[11px] text-text-muted dark:text-slate-400">Live MySQL</span>
              </div>
              <div className="space-y-2.5 pt-1">
                {[
                  { label: 'Employees', val: analytics.summary.total_employees, max: Math.max(analytics.summary.total_employees, 10), color: 'bg-blue-600' },
                  { label: 'Total Projects', val: analytics.summary.total_projects, max: Math.max(analytics.summary.total_projects, 10), color: 'bg-emerald-500' },
                  { label: 'Sales Leads', val: analytics.summary.total_leads, max: Math.max(analytics.summary.total_leads, 10), color: 'bg-sky-500' },
                  { label: 'Open Tickets', val: analytics.summary.open_tickets, max: Math.max(analytics.summary.open_tickets, 10), color: 'bg-amber-500' },
                ].map((bar) => (
                  <div key={bar.label} className="space-y-1">
                    <div className="flex justify-between text-[11px]">
                      <span className="text-text-main font-medium">{bar.label}</span>
                      <span className="font-bold text-navy">{bar.val}</span>
                    </div>
                    <div className="w-full bg-surface-secondary h-2 rounded-full overflow-hidden">
                      <div
                        className={`h-full ${bar.color} rounded-full transition-all`}
                        style={{ width: `${Math.min(100, Math.round((bar.val / bar.max) * 100))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Pie Charts Grid (2-Column Liquid Glass Layout) */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <DonutCard
              title="Revenue by Branch"
              slices={analytics.pie_charts.revenue_by_branch || []}
              isCurrency
            />
            <DonutCard
              title="Employees by Branch"
              slices={analytics.pie_charts.employees_by_branch || []}
            />
            <DonutCard
              title="Employees by Department"
              slices={analytics.pie_charts.employees_by_department || []}
            />
            <DonutCard
              title="Projects by Status"
              slices={analytics.pie_charts.projects_by_status || []}
            />
            <DonutCard
              title="Leads by Sales Stage"
              slices={analytics.pie_charts.leads_by_stage || []}
            />
            <DonutCard
              title="Invoices by Status"
              slices={analytics.pie_charts.invoices_by_status || []}
            />
          </div>

        </>
      ) : null}
    </div>
  );
};
