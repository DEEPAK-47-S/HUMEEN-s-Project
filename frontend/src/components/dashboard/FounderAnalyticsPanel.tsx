import React, { useEffect, useState } from 'react';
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
  const total = slices.reduce((acc, s) => acc + (s.value || 0), 0);

  return (
    <div className="bg-white border border-border rounded-xl p-4 shadow-xs">
      <div className="flex items-center justify-between mb-3">
        <h4 className="text-xs font-bold text-navy">{title}</h4>
        <PieChart className="w-3.5 h-3.5 text-primary" />
      </div>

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
                    strokeWidth="4.5"
                    strokeDasharray={dashArray}
                    strokeDashoffset={dashOffset}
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
  const [period, setPeriod] = useState<'daily' | 'weekly' | 'monthly' | 'yearly'>('monthly');
  const [branchFilter, setBranchFilter] = useState<string>('ALL');
  const [asOfDate, setAsOfDate] = useState<string>('');
  const [asOfTime, setAsOfTime] = useState<string>('10:30');
  const [hoveredTrendIdx, setHoveredTrendIdx] = useState<number | null>(null);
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
              onChange={(e) => setBranchFilter(e.target.value)}
              className="bg-transparent text-xs font-semibold text-navy focus:outline-none"
            >
              <option value="ALL">All Branches</option>
              <option value="CH">Chennai (CH)</option>
              <option value="CBE">Coimbatore (CBE)</option>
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
                className="bg-white dark:bg-slate-900 border border-border dark:border-slate-700/80 rounded-xl p-4 shadow-sm flex items-center justify-between transition-colors"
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

          {/* Pie Charts Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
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

          {/* Chronological Historical Timeline */}
          <div className="bg-white border border-border rounded-xl p-4 shadow-xs">
            <h3 className="text-xs font-bold text-navy mb-3">
              Chronological Company Timeline ({analytics.timeline_events.length} events)
            </h3>
            {analytics.timeline_events.length === 0 ? (
              <div className="py-6 text-center text-xs text-text-muted bg-surface-secondary rounded-lg">
                Historical data unavailable for this period
              </div>
            ) : (
              <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                {analytics.timeline_events.map((ev) => (
                  <div
                    key={ev.id}
                    className="flex items-start justify-between p-2.5 rounded-lg bg-surface-secondary border border-border/60 text-xs"
                  >
                    <div>
                      <span className="font-bold text-navy">{ev.action}</span>
                      <span className="text-text-muted ml-2">
                        ({ev.entity_type}
                        {ev.entity_id ? ` • ${ev.entity_id.slice(0, 8)}` : ''})
                      </span>
                    </div>
                    <span className="text-[11px] text-text-subtle whitespace-nowrap ml-3">
                      {ev.timestamp ? new Date(ev.timestamp).toLocaleString('en-IN') : ''}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
          {/* 5-Year (2022-2026) Multi-Chart Analytics Grid: Line, Bar, Pie, Donut & Histogram (10+ Variances) */}
          {(() => {
            const labels10 =
              period === 'daily'
                ? ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8', 'D9', 'D10']
                : period === 'weekly'
                ? ['W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7', 'W8', 'W9', 'W10']
                : period === 'yearly'
                ? ['2022-H1', '2022-H2', '2023-H1', '2023-H2', '2024-H1', '2024-H2', '2025-H1', '2025-H2', '2026-H1', '2026-H2']
                : ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct'];
            const rev10 = [18, 24, 29, 34, 41, 48, 53, 62, 74, 91];
            const exp10 = [12, 15, 18, 20, 23, 27, 29, 33, 38, 44];
            const pie10: PieSlice[] = [
              { name: 'Digital Mktg', value: 24 }, { name: 'Web Dev', value: 19 },
              { name: 'SaaS ERP', value: 16 }, { name: 'Mobile Apps', value: 12 },
              { name: 'AI Agents', value: 10 }, { name: 'Video Prod', value: 6 },
              { name: 'SEO', value: 5 }, { name: 'Branding', value: 4 },
              { name: 'Consulting', value: 2 }, { name: 'Support', value: 2 },
            ];
            const hist10 = [4, 7, 12, 19, 26, 22, 15, 9, 5, 3];
            const histLabels = ['<10k', '20k', '30k', '50k', '75k', '1L', '1.5L', '2L', '3L', '5L+'];
            const pieTotal = pie10.reduce((s, x) => s + x.value, 0);
            let pAcc = 0;
            const pieStops = pie10.map((s, i) => {
              const st = (pAcc / pieTotal) * 360;
              pAcc += s.value;
              const en = (pAcc / pieTotal) * 360;
              return `${COLORS[i % COLORS.length]} ${st}deg ${en}deg`;
            }).join(', ');

            return (
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
                {/* 1. Line Chart (10-Point 5-Year Revenue vs Expense) */}
                <div className="bg-surface-secondary/60 border border-border rounded-xl p-4">
                  <div className="text-xs font-bold text-navy mb-2">5-Year Revenue vs Expense (Line • {period})</div>
                  <svg viewBox="0 0 300 110" className="w-full h-36">
                    <polyline fill="none" stroke="#2563eb" strokeWidth="2.5" points={rev10.map((v, i) => `${15 + i * 30},${95 - v * 0.85}`).join(' ')} />
                    <polyline fill="none" stroke="#ef4444" strokeWidth="2" strokeDasharray="4 2" points={exp10.map((v, i) => `${15 + i * 30},${95 - v * 0.85}`).join(' ')} />
                    {labels10.map((lb, i) => (
                      <text key={lb} x={15 + i * 30} y="107" textAnchor="middle" fontSize="7" fill="#64748b">{lb}</text>
                    ))}
                  </svg>
                </div>

                {/* 2. Bar Chart (10-Point Growth) */}
                <div className="bg-surface-secondary/60 border border-border rounded-xl p-4">
                  <div className="text-xs font-bold text-navy mb-2">10-Period Growth (Bar Chart)</div>
                  <div className="h-36 flex items-end justify-between gap-1 pt-4">
                    {rev10.map((v, i) => (
                      <div key={labels10[i]} className="flex-1 flex flex-col items-center">
                        <div className="w-full bg-primary/85 rounded-t" style={{ height: `${Math.max(8, v)}%` }} title={`${labels10[i]}: ₹${v}L`} />
                        <span className="text-[9px] text-text-muted mt-1 truncate w-full text-center">{labels10[i]}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* 3. Histogram (10-Bucket Deal Size Distribution) */}
                <div className="bg-surface-secondary/60 border border-border rounded-xl p-4">
                  <div className="text-xs font-bold text-navy mb-2">Deal Size Distribution (Histogram)</div>
                  <div className="h-36 flex items-end justify-between gap-0.5 pt-4">
                    {hist10.map((v, i) => (
                      <div key={histLabels[i]} className="flex-1 flex flex-col items-center">
                        <div className="w-full bg-emerald-500/85 border-r border-white" style={{ height: `${v * 3.5}%` }} title={`${histLabels[i]}: ${v} deals`} />
                        <span className="text-[8px] text-text-muted mt-1">{histLabels[i]}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* 4. Pie Chart (10-Service Revenue Mix) */}
                <div className="bg-surface-secondary/60 border border-border rounded-xl p-4">
                  <div className="text-xs font-bold text-navy mb-2">10-Service Revenue Mix (Pie Chart)</div>
                  <div className="flex items-center gap-3">
                    <div className="w-24 h-24 rounded-full shrink-0" style={{ background: `conic-gradient(${pieStops})` }} />
                    <div className="grid grid-cols-2 gap-x-2 gap-y-0.5 text-[10px] flex-1">
                      {pie10.map((s, i) => (
                        <div key={s.name} className="flex items-center gap-1 truncate">
                          <span className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                          <span className="truncate">{s.name} ({s.value}%)</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* 5. Donut Chart (10-Department Workforce Allocation) */}
                <DonutCard title="10-Department Allocation (Donut)" slices={pie10} />
              </div>
            );
          })()}
        </>
      ) : null}
    </div>
  );
};
