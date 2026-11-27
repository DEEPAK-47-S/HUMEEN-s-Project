import React, { useEffect, useState } from 'react';
import api from '../services/api';
import { DashboardMetrics } from '../types';
import { useAuthStore } from '../stores/authStore';
import { 
  Users, 
  Building2, 
  Layers, 
  TrendingUp, 
  CheckCircle, 
  MapPin, 
  Bot, 
  ArrowUpRight 
} from 'lucide-react';

export const DashboardPage: React.FC = () => {
  const { user, activeBranchId } = useAuthStore();
  const [data, setData] = useState<DashboardMetrics | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.get<DashboardMetrics>('/dashboard/overview')
      .then((res) => setData(res.data))
      .catch((err) => console.error('Dashboard error:', err))
      .finally(() => setLoading(false));
  }, [activeBranchId]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64 text-sm text-text-muted">
        Loading real-time executive dashboard...
      </div>
    );
  }

  const isFounder = user?.roles.includes('Founder');

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="bg-white border border-border rounded-xl p-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-xs">
        <div>
          <div className="flex items-center space-x-2">
            <h1 className="text-xl font-bold text-navy">Executive Operations Overview</h1>
            <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-blue-100 text-primary">
              {data?.branch_scope === 'ALL_BRANCHES' ? 'Consolidated (All Branches)' : 'Branch Scoped'}
            </span>
          </div>
          <p className="text-xs text-text-muted mt-1">
            Real-time telemetry and organizational performance from centralized MySQL storage.
          </p>
        </div>

        {isFounder && (
          <div className="flex items-center space-x-2 bg-gradient-to-r from-blue-600 to-indigo-600 text-white px-4 py-2 rounded-lg text-xs font-semibold shadow-xs">
            <Bot className="w-4 h-4 text-white" />
            <span>Founder Multi-Agent AI Active</span>
          </div>
        )}
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-border rounded-xl p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">Total Staff</span>
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-primary flex items-center justify-center">
              <Users className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-text-main mt-2">{data?.metrics.total_employees}</div>
          <div className="text-xs text-green-600 font-medium flex items-center mt-1">
            <CheckCircle className="w-3 h-3 mr-1" />
            <span>{data?.metrics.active_employees} Active on Payroll</span>
          </div>
        </div>

        <div className="bg-white border border-border rounded-xl p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">Active Branches</span>
            <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center">
              <Building2 className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-text-main mt-2">{data?.metrics.total_branches}</div>
          <div className="text-xs text-text-muted mt-1">Chennai & Coimbatore</div>
        </div>

        <div className="bg-white border border-border rounded-xl p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">Departments</span>
            <div className="w-8 h-8 rounded-lg bg-amber-50 text-amber-600 flex items-center justify-center">
              <Layers className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-text-main mt-2">{data?.metrics.total_departments}</div>
          <div className="text-xs text-text-muted mt-1">AI, Sales, HR, Finance, Ops</div>
        </div>

        <div className="bg-white border border-border rounded-xl p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">Operating Status</span>
            <div className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <TrendingUp className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-bold text-emerald-600 mt-2">Optimal</div>
          <div className="text-xs text-text-muted mt-1">Zero-sync drift</div>
        </div>
      </div>

      {/* Branch & Department Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Branch Headcount Comparison */}
        <div className="bg-white border border-border rounded-xl p-6 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-bold text-navy flex items-center space-x-2">
              <MapPin className="w-4 h-4 text-primary" />
              <span>Branch Headcount Comparison</span>
            </h2>
            <span className="text-xs text-text-muted">Live sync</span>
          </div>

          <div className="space-y-4">
            {data?.branch_distribution.map((b) => (
              <div key={b.branch_id} className="p-4 rounded-lg bg-surface-secondary border border-border">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <span className="w-2.5 h-2.5 rounded-full bg-primary"></span>
                    <span className="font-semibold text-sm text-text-main">{b.branch_name}</span>
                    <span className="text-xs bg-white border border-border px-1.5 py-0.5 rounded text-text-muted">
                      {b.branch_code}
                    </span>
                  </div>
                  <span className="text-sm font-bold text-primary">{b.headcount} Staff</span>
                </div>
                <div className="w-full bg-slate-200 h-2 rounded-full mt-3 overflow-hidden">
                  <div 
                    className="bg-primary h-2 rounded-full" 
                    style={{ width: `${Math.min(100, (b.headcount / (data.metrics.total_employees || 1)) * 100)}%` }}
                  ></div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Department Distribution */}
        <div className="bg-white border border-border rounded-xl p-6 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-bold text-navy flex items-center space-x-2">
              <Layers className="w-4 h-4 text-primary" />
              <span>Department Distribution</span>
            </h2>
            <span className="text-xs text-text-muted">Multi-Branch</span>
          </div>

          <div className="divide-y divide-border">
            {data?.department_distribution.map((d) => (
              <div key={d.department_id} className="py-3 flex items-center justify-between first:pt-0 last:pb-0">
                <span className="text-sm font-medium text-text-main">{d.department_name}</span>
                <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-blue-50 text-primary border border-blue-100">
                  {d.headcount} Members
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
