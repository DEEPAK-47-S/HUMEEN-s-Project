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
  ArrowUpRight,
  Briefcase,
  CalendarDays,
  ShieldCheck,
  Clock,
  Sparkles
} from 'lucide-react';
import { NavLink } from 'react-router-dom';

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
      <div className="flex items-center justify-center h-72 text-xs font-medium text-text-muted">
        <div className="flex items-center space-x-2">
          <div className="w-4 h-4 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
          <span>Loading real-time executive dashboard...</span>
        </div>
      </div>
    );
  }

  const isFounder = Boolean(user?.roles?.includes('Founder') || user?.roles?.includes('Super Admin'));

  return (
    <div className="space-y-6 antialiased">
      {/* Top Corporate Graphic Banner */}
      <div className="w-full rounded-md overflow-hidden border border-border shadow-2xs bg-white">
        <img 
          src="/enterprise-banner.svg" 
          alt="HUMEEN OS Enterprise Operations" 
          className="w-full h-auto max-h-28 object-cover" 
        />
      </div>

      {/* Top Banner Details */}
      <div className="bg-white border border-border rounded-md p-5 md:p-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-4 shadow-2xs">
        <div>
          <div className="flex items-center space-x-2">
            <h1 className="text-lg md:text-xl font-bold text-navy">Executive Operations Overview</h1>
            <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-blue-50 text-primary border border-blue-200">
              {data?.branch_scope === 'ALL_BRANCHES' ? 'Consolidated (All Branches)' : 'Branch Scoped'}
            </span>
          </div>
          <p className="text-xs text-text-muted mt-1">
            Real-time multi-branch business telemetry across People, CRM, and Engineering Delivery.
          </p>
        </div>

        {isFounder && (
          <NavLink
            to="/founder"
            className="inline-flex items-center space-x-2 bg-primary hover:bg-primary-hover text-white px-3.5 py-2 rounded-lg text-xs font-semibold shadow-xs transition-colors"
          >
            <Bot className="w-4 h-4 text-white" />
            <span>Open Founder AI Command</span>
          </NavLink>
        )}
      </div>

      {/* Primary KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-border rounded-xl p-4 shadow-2xs hover:shadow-xs transition-shadow">
          <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-2">
            <span>Total Workforce</span>
            <Users className="w-4 h-4 text-primary" />
          </div>
          <div className="text-2xl font-black text-navy">{data?.metrics?.total_employees ?? 0}</div>
          <div className="mt-2 text-[11px] text-text-muted flex items-center justify-between">
            <span>{data?.metrics?.active_employees ?? 0} Active Staff</span>
            <span className="text-emerald-600 font-semibold flex items-center">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mr-1"></span>
              98% Staffing
            </span>
          </div>
        </div>

        <div className="bg-white border border-border rounded-xl p-4 shadow-2xs hover:shadow-xs transition-shadow">
          <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-2">
            <span>Operating Branches</span>
            <Building2 className="w-4 h-4 text-primary" />
          </div>
          <div className="text-2xl font-black text-navy">{data?.metrics?.total_branches ?? 2}</div>
          <div className="mt-2 text-[11px] text-text-muted flex items-center justify-between">
            <span>Chennai HQ & Coimbatore</span>
            <span className="text-blue-600 font-semibold">Synchronized</span>
          </div>
        </div>

        <div className="bg-white border border-border rounded-xl p-4 shadow-2xs hover:shadow-xs transition-shadow">
          <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-2">
            <span>CRM & Projects</span>
            <Briefcase className="w-4 h-4 text-primary" />
          </div>
          <div className="text-2xl font-black text-navy">
            {data?.department_distribution?.length ?? 4}
          </div>
          <div className="mt-2 text-[11px] text-text-muted flex items-center justify-between">
            <span>Active divisions</span>
            <NavLink to="/projects" className="text-primary hover:underline font-semibold flex items-center">
              <span>View</span>
              <ArrowUpRight className="w-3 h-3 ml-0.5" />
            </NavLink>
          </div>
        </div>

        <div className="bg-white border border-border rounded-xl p-4 shadow-2xs hover:shadow-xs transition-shadow">
          <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-2">
            <span>Departments</span>
            <Layers className="w-4 h-4 text-primary" />
          </div>
          <div className="text-2xl font-black text-navy">{data?.metrics?.total_departments ?? 0}</div>
          <div className="mt-2 text-[11px] text-text-muted flex items-center justify-between">
            <span>Engineering, Sales, HR</span>
            <span className="text-emerald-600 font-semibold">100% Operational</span>
          </div>
        </div>
      </div>

      {/* Secondary Operational Sections */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Quick Module Launchers */}
        <div className="lg:col-span-2 bg-white border border-border rounded-xl p-5 shadow-2xs space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-navy">Priority Enterprise Modules</h2>
            <span className="text-[11px] text-text-muted">Direct Shortcuts</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            <NavLink
              to="/crm"
              className="p-3 border border-border rounded-lg hover:border-primary/50 hover:bg-surface-secondary transition-all text-left"
            >
              <Briefcase className="w-5 h-5 text-primary mb-1.5" />
              <div className="text-xs font-bold text-navy">CRM & Pipeline</div>
              <div className="text-[10px] text-text-muted">8-Stage Sales Funnel</div>
            </NavLink>

            <NavLink
              to="/projects"
              className="p-3 border border-border rounded-lg hover:border-primary/50 hover:bg-surface-secondary transition-all text-left"
            >
              <CheckCircle className="w-5 h-5 text-primary mb-1.5" />
              <div className="text-xs font-bold text-navy">Projects & Tasks</div>
              <div className="text-[10px] text-text-muted">Gantt & Kanban Views</div>
            </NavLink>

            <NavLink
              to="/work-reports"
              className="p-3 border border-border rounded-lg hover:border-primary/50 hover:bg-surface-secondary transition-all text-left"
            >
              <ShieldCheck className="w-5 h-5 text-primary mb-1.5" />
              <div className="text-xs font-bold text-navy">Daily Work Reports</div>
              <div className="text-[10px] text-text-muted">DWR Reviews & Audit</div>
            </NavLink>

            <NavLink
              to="/attendance"
              className="p-3 border border-border rounded-lg hover:border-primary/50 hover:bg-surface-secondary transition-all text-left"
            >
              <Clock className="w-5 h-5 text-primary mb-1.5" />
              <div className="text-xs font-bold text-navy">Attendance & Clock</div>
              <div className="text-[10px] text-text-muted">Shifts & Overtime</div>
            </NavLink>

            <NavLink
              to="/leaves"
              className="p-3 border border-border rounded-lg hover:border-primary/50 hover:bg-surface-secondary transition-all text-left"
            >
              <CalendarDays className="w-5 h-5 text-primary mb-1.5" />
              <div className="text-xs font-bold text-navy">Leave Balance</div>
              <div className="text-[10px] text-text-muted">Auto Roster Sync</div>
            </NavLink>

            <NavLink
              to="/founder/workflows"
              className="p-3 border border-border rounded-lg hover:border-primary/50 hover:bg-surface-secondary transition-all text-left"
            >
              <Sparkles className="w-5 h-5 text-primary mb-1.5" />
              <div className="text-xs font-bold text-navy">DAG Workflows</div>
              <div className="text-[10px] text-text-muted">Autonomous Engine</div>
            </NavLink>
          </div>
        </div>

        {/* Branch Overview Card */}
        <div className="bg-white border border-border rounded-xl p-5 shadow-2xs space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-navy">Multi-Branch Telemetry</h2>
            <Building2 className="w-4 h-4 text-text-muted" />
          </div>
          <div className="space-y-3">
            <div className="p-3 rounded-lg border border-border bg-surface-secondary">
              <div className="flex items-center justify-between text-xs font-bold text-navy">
                <span>Chennai Headquarters (CHN)</span>
                <span className="text-[10px] bg-blue-100 text-primary px-1.5 py-0.5 rounded font-semibold">Primary</span>
              </div>
              <p className="text-[11px] text-text-muted mt-1">
                OMR IT Corridor • Engineering, Sales & Executive Leadership
              </p>
            </div>

            <div className="p-3 rounded-lg border border-border bg-surface-secondary">
              <div className="flex items-center justify-between text-xs font-bold text-navy">
                <span>Coimbatore Branch (CBE)</span>
                <span className="text-[10px] bg-slate-100 text-slate-700 px-1.5 py-0.5 rounded font-semibold">Branch</span>
              </div>
              <p className="text-[11px] text-text-muted mt-1">
                Avinashi Road • Operations, Client Delivery & Support
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
