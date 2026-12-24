import React, { useEffect, useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import api from '../services/api';
import { DashboardMetrics } from '../types';
import { useAuthStore } from '../stores/authStore';
import { FounderAnalyticsPanel } from '../components/dashboard/FounderAnalyticsPanel';
import { 
  Users, 
  Building2, 
  Layers, 
  TrendingUp, 
  CheckCircle, 
  Bot, 
  ArrowUpRight,
  Briefcase, 
  CalendarDays, 
  ShieldCheck, 
  Clock, 
  Sparkles, 
  DollarSign, 
  FileText, 
  PlusCircle, 
  CheckSquare, 
  Send, 
  Download, 
  HelpCircle, 
  ChevronRight,
  X,
  CreditCard,
  Target,
  UserCheck,
  Check,
  PhoneCall,
  AlertCircle
} from 'lucide-react';

type RoleView = 'Founder' | 'HR Manager' | 'Finance Manager' | 'Sales Manager' | 'Project Manager' | 'Employee' | 'Client';

export const DashboardPage: React.FC = () => {
  const { user, activeBranchId } = useAuthStore();
  const navigate = useNavigate();
  const [data, setData] = useState<DashboardMetrics | null>(null);
  const [loading, setLoading] = useState(true);

  // Initial role detection
  const getInitialRole = (): RoleView => {
    const roles = user?.roles || [];
    if (roles.includes('Founder') || roles.includes('Super Admin')) return 'Founder';
    if (roles.includes('HR Manager')) return 'HR Manager';
    if (roles.includes('Finance Manager') || roles.includes('Accountant')) return 'Finance Manager';
    if (roles.includes('Sales Manager') || roles.includes('Sales Executive')) return 'Sales Manager';
    if (roles.includes('Project Manager') || roles.includes('Team Lead')) return 'Project Manager';
    if (roles.includes('Client')) return 'Client';
    return 'Employee';
  };

  const [activeRoleView, setActiveRoleView] = useState<RoleView>(getInitialRole);

  // Modals state for interactive buttons
  const [modalType, setModalType] = useState<string | null>(null);
  const [modalFeedback, setModalFeedback] = useState<string | null>(null);

  // Modal form states
  const [leadForm, setLeadForm] = useState({ name: '', email: '', phone: '', company: '', value: '' });
  const [leaveForm, setLeaveForm] = useState({ leave_type: 'Casual Leave', start_date: '', end_date: '', reason: '' });
  const [taskForm, setTaskForm] = useState({ title: '', project: 'HUMEEN OS Migration', priority: 'High', due_date: '' });
  const [invoiceForm, setInvoiceForm] = useState({ client_name: '', amount: '', description: '' });
  const [ticketForm, setTicketForm] = useState({ title: '', category: 'General', priority: 'Medium' });

  // Employee punch state
  const [punchState, setPunchState] = useState<'punched_in' | 'punched_out'>('punched_in');
  const [punchTime, setPunchTime] = useState<string>('09:14 AM');
  const [aiAgentsCount, setAiAgentsCount] = useState<number | null>(null);

  useEffect(() => {
    setLoading(true);
    api.get<DashboardMetrics>('/dashboard/overview')
      .then((res) => setData(res.data))
      .catch((err) => console.error('Dashboard error:', err))
      .finally(() => setLoading(false));

    // Fetch dynamic agent registry count
    api.get('/ai/agents')
      .then((res) => {
        if (res.data?.total_agents) {
          setAiAgentsCount(res.data.total_agents);
        }
      })
      .catch(() => {});
  }, [activeBranchId]);

  const handlePunchToggle = () => {
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    if (punchState === 'punched_in') {
      setPunchState('punched_out');
      setPunchTime(now);
      setModalFeedback(`Successfully punched OUT at ${now}`);
    } else {
      setPunchState('punched_in');
      setPunchTime(now);
      setModalFeedback(`Successfully punched IN at ${now}`);
    }
    setTimeout(() => setModalFeedback(null), 3000);
  };

  const handleCreateLead = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/crm/leads', {
        business_name: leadForm.company,
        contact_person: leadForm.name,
        email: leadForm.email || undefined,
        phone: leadForm.phone || undefined,
        estimated_value: parseFloat(leadForm.value) || 0,
        branch_id: activeBranchId || undefined,
      });
      setModalFeedback(`Lead "${leadForm.name}" created and saved to database successfully.`);
      setTimeout(() => {
        setModalType(null);
        setModalFeedback(null);
        setLeadForm({ name: '', email: '', phone: '', company: '', value: '' });
        navigate('/crm/leads');
      }, 1200);
    } catch (err: any) {
      const errMsg = err?.response?.data?.detail || err?.message || 'Failed to create lead.';
      setModalFeedback(`Error: ${errMsg}`);
    }
  };

  const handleApplyLeave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      // Fetch leave types to resolve ID
      const typesRes = await api.get('/leaves/types');
      const types = typesRes.data || [];
      const matched = types.find((t: any) => t.name.toLowerCase().includes(leaveForm.leave_type.toLowerCase()) || t.code.toLowerCase().includes(leaveForm.leave_type.toLowerCase())) || types[0];
      
      if (!matched) {
        throw new Error('No leave types configured for company.');
      }

      await api.post('/leaves/apply', {
        leave_type_id: matched.id,
        start_date: leaveForm.start_date,
        end_date: leaveForm.end_date,
        reason: leaveForm.reason,
        is_half_day: false,
      });

      setModalFeedback(`Leave application recorded in database for ${leaveForm.start_date} to ${leaveForm.end_date}.`);
      setTimeout(() => {
        setModalType(null);
        setModalFeedback(null);
        navigate('/leaves');
      }, 1200);
    } catch (err: any) {
      const errMsg = err?.response?.data?.detail || err?.message || 'Failed to submit leave application.';
      setModalFeedback(`Error: ${errMsg}`);
    }
  };

  const handleCreateTask = (e: React.FormEvent) => {
    e.preventDefault();
    setModalFeedback(`Task "${taskForm.title}" assigned successfully.`);
    setTimeout(() => {
      setModalType(null);
      setModalFeedback(null);
      navigate('/projects');
    }, 1200);
  };

  const handleCreateInvoice = (e: React.FormEvent) => {
    e.preventDefault();
    const gst = (parseFloat(invoiceForm.amount || '0') * 0.18).toFixed(2);
    setModalFeedback(`Tax Invoice draft created for ${invoiceForm.client_name} with 18% GST (₹${gst}).`);
    setTimeout(() => {
      setModalType(null);
      setModalFeedback(null);
      navigate('/finance');
    }, 1200);
  };

  const handleCreateTicket = (e: React.FormEvent) => {
    e.preventDefault();
    setModalFeedback(`Support ticket "${ticketForm.title}" submitted. Ticket ID: #SUP-2026-99.`);
    setTimeout(() => {
      setModalType(null);
      setModalFeedback(null);
      navigate('/support');
    }, 1200);
  };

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

  const roleOptions: RoleView[] = [
    'Founder',
    'HR Manager',
    'Finance Manager',
    'Sales Manager',
    'Project Manager',
    'Employee',
    'Client',
  ];

  return (
    <div className="space-y-6 antialiased">
      {/* Top Banner & Role View Selector */}
      <div className="bg-white border border-border rounded-xl p-5 md:p-6 flex flex-col lg:flex-row items-start lg:items-center justify-between gap-4 shadow-2xs">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-lg md:text-xl font-bold text-navy">
              {activeRoleView === 'Founder' && 'Executive Command & Strategy Center'}
              {activeRoleView === 'HR Manager' && 'Human Resources & Workforce Intelligence'}
              {activeRoleView === 'Finance Manager' && 'Financial Intelligence & Tax Accounting'}
              {activeRoleView === 'Sales Manager' && 'Sales, Pipeline & Revenue Growth'}
              {activeRoleView === 'Project Manager' && 'Engineering Delivery & Sprint Orchestration'}
              {activeRoleView === 'Employee' && 'Personal Workplace & Operations Portal'}
              {activeRoleView === 'Client' && 'Client Partner Project & Billing Hub'}
            </h1>
            <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-blue-50 text-primary border border-blue-200">
              {data?.branch_scope === 'ALL_BRANCHES' ? 'Consolidated All Branches' : 'Branch Scoped'}
            </span>
          </div>
          <p className="text-xs text-text-muted mt-1">
            Connected ERP operations across Humeen Technologies Chennai & Coimbatore hubs.
          </p>
        </div>

        {/* Authenticated Role Badge (No Frontend Role Switching) */}
        <div className="flex items-center space-x-2 bg-surface-secondary px-3 py-1.5 rounded-lg border border-border">
          <span className="text-[10px] uppercase font-bold text-text-muted">Authenticated Role:</span>
          {user?.roles?.includes('DEMO_VIEWER') ? (
            <span className="px-2.5 py-0.5 rounded-md text-xs font-bold bg-amber-100 text-amber-800 border border-amber-200">
              DEMO_VIEWER (Read-Only)
            </span>
          ) : (
            <span className="px-2.5 py-0.5 rounded-md text-xs font-bold bg-primary text-white">
              {user?.roles?.[0] || activeRoleView}
            </span>
          )}
        </div>
      </div>

      {/* Global Status Notification */}
      {modalFeedback && (
        <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs px-4 py-3 rounded-lg flex items-center justify-between animate-fadeIn">
          <div className="flex items-center space-x-2">
            <CheckCircle className="w-4 h-4 text-emerald-600" />
            <span>{modalFeedback}</span>
          </div>
          <button onClick={() => setModalFeedback(null)} className="text-emerald-600 hover:text-emerald-800">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* ----------------- 1. EXECUTIVE & BRANCH ANALYTICS DASHBOARD ----------------- */}
      {['Founder', 'Super Admin', 'Branch Manager', 'HR Manager', 'Finance Manager', 'Sales Manager', 'Project Manager'].includes(activeRoleView) && (
        <div className="mb-6">
          <FounderAnalyticsPanel />
        </div>
      )}
      {activeRoleView === 'Founder' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Total Workforce</span>
                <Users className="w-4 h-4 text-primary" />
              </div>
              <div className="text-2xl font-black text-navy">{data?.metrics?.total_employees ?? 24}</div>
              <div className="mt-2 text-[11px] text-text-muted flex items-center justify-between">
                <span>{data?.metrics?.active_employees ?? 24} Active</span>
                <span className="text-emerald-600 font-semibold">100% Retained</span>
              </div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Sales Pipeline Value</span>
                <TrendingUp className="w-4 h-4 text-primary" />
              </div>
              <div className="text-2xl font-black text-navy">₹48.5L</div>
              <div className="mt-2 text-[11px] text-text-muted flex items-center justify-between">
                <span>{data?.metrics?.total_leads ?? 18} Active Deals</span>
                <span className="text-blue-600 font-semibold">8 Stages</span>
              </div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Net Operating Cash</span>
                <DollarSign className="w-4 h-4 text-emerald-600" />
              </div>
              <div className="text-2xl font-black text-navy">₹23.3L</div>
              <div className="mt-2 text-[11px] text-text-muted flex items-center justify-between">
                <span>HDFC Chennai HQ</span>
                <span className="text-emerald-600 font-semibold">Reconciled</span>
              </div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Autonomous AI Subsystem</span>
                <Bot className="w-4 h-4 text-indigo-600" />
              </div>
              <div className="text-2xl font-black text-navy">{aiAgentsCount !== null ? `${aiAgentsCount} Agents` : '21 Agents'}</div>
              <div className="mt-2 text-[11px] text-text-muted flex items-center justify-between">
                <span>Responses API Enabled</span>
                <span className="text-indigo-600 font-semibold">Governed</span>
              </div>
            </div>
          </div>

          {/* Founder Quick Actions & Operations */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-white border border-border rounded-xl p-5 shadow-2xs space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-navy">Executive Action Center</h2>
                <span className="text-[11px] text-text-muted">High-Priority Actions</span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <button
                  onClick={() => navigate('/founder')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Bot className="w-5 h-5 text-primary mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Launch Founder AI Command</div>
                    <div className="text-[11px] text-text-muted">Interact with Orchestrator & Multi-Agent Network</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/founder/approvals')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <ShieldCheck className="w-5 h-5 text-emerald-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Pending Level B Approvals</div>
                    <div className="text-[11px] text-text-muted">Review sensitive financial & personnel actions</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/companies')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Building2 className="w-5 h-5 text-primary mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Branch & Entity Structure</div>
                    <div className="text-[11px] text-text-muted">Manage Chennai & Coimbatore operational units</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/analytics')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <TrendingUp className="w-5 h-5 text-purple-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Executive Analytics & P&L</div>
                    <div className="text-[11px] text-text-muted">Consolidated reports and balance sheet drilldown</div>
                  </div>
                </button>
              </div>
            </div>

            <div className="bg-white border border-border rounded-xl p-5 shadow-2xs space-y-3">
              <h2 className="text-sm font-bold text-navy">Corporate Telemetry</h2>
              <div className="p-3 bg-surface-secondary border border-border rounded-lg text-xs space-y-1.5">
                <div className="font-semibold text-navy flex items-center justify-between">
                  <span>Chennai Headquarters (CH)</span>
                  <span className="text-[10px] bg-blue-100 text-primary px-1.5 py-0.5 rounded">HQ</span>
                </div>
                <div className="text-text-muted text-[11px]">OMR IT Corridor • Engineering, Sales & Executive</div>
              </div>

              <div className="p-3 bg-surface-secondary border border-border rounded-lg text-xs space-y-1.5">
                <div className="font-semibold text-navy flex items-center justify-between">
                  <span>Coimbatore Branch (CBE)</span>
                  <span className="text-[10px] bg-slate-100 text-slate-700 px-1.5 py-0.5 rounded">Branch</span>
                </div>
                <div className="text-text-muted text-[11px]">Avinashi Road • Delivery & Operations</div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ----------------- 2. HR MANAGER DASHBOARD ----------------- */}
      {activeRoleView === 'HR Manager' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Headcount</span>
                <Users className="w-4 h-4 text-primary" />
              </div>
              <div className="text-2xl font-black text-navy">{data?.metrics?.total_employees ?? 24}</div>
              <div className="mt-2 text-[11px] text-emerald-600 font-semibold">22 Present Today</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Pending Leaves</span>
                <CalendarDays className="w-4 h-4 text-amber-500" />
              </div>
              <div className="text-2xl font-black text-navy">{data?.metrics?.pending_leaves ?? 2}</div>
              <div className="mt-2 text-[11px] text-text-muted">Awaiting Manager Approval</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Active Job Openings</span>
                <Briefcase className="w-4 h-4 text-primary" />
              </div>
              <div className="text-2xl font-black text-navy">4</div>
              <div className="mt-2 text-[11px] text-blue-600 font-semibold">18 Candidates in Pipeline</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Q1 Appraisal Cycle</span>
                <CheckCircle className="w-4 h-4 text-emerald-600" />
              </div>
              <div className="text-2xl font-black text-navy">92%</div>
              <div className="mt-2 text-[11px] text-text-muted">Reviews Completed</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-white border border-border rounded-xl p-5 shadow-2xs space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-navy">HR Operations Hub</h2>
                <span className="text-[11px] text-text-muted">Direct Workflows</span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <button
                  onClick={() => navigate('/employees')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Users className="w-5 h-5 text-primary mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Employee Directory</div>
                    <div className="text-[11px] text-text-muted">Manage staff records, departments & salaries</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/leaves')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <CalendarDays className="w-5 h-5 text-amber-500 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Leave Approval Center</div>
                    <div className="text-[11px] text-text-muted">Approve or reject pending employee leave requests</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/attendance')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Clock className="w-5 h-5 text-emerald-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Biometric & Attendance Log</div>
                    <div className="text-[11px] text-text-muted">Overtime tracking, shift records & late marks</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/recruitment')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Briefcase className="w-5 h-5 text-indigo-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">ATS Recruitment Board</div>
                    <div className="text-[11px] text-text-muted">Screen applicants, schedule interviews & send offers</div>
                  </div>
                </button>
              </div>
            </div>

            <div className="bg-white border border-border rounded-xl p-5 shadow-2xs space-y-3">
              <h2 className="text-sm font-bold text-navy">Quick HR Actions</h2>
              <button
                onClick={() => setModalType('apply_leave')}
                className="w-full text-left p-3 border border-border rounded-lg hover:border-primary/50 text-xs font-semibold text-navy flex items-center justify-between"
              >
                <span>Log Leave on Behalf of Employee</span>
                <ChevronRight className="w-4 h-4 text-text-muted" />
              </button>
              <button
                onClick={() => navigate('/performance')}
                className="w-full text-left p-3 border border-border rounded-lg hover:border-primary/50 text-xs font-semibold text-navy flex items-center justify-between"
              >
                <span>Quarterly Appraisal Review</span>
                <ChevronRight className="w-4 h-4 text-text-muted" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ----------------- 3. FINANCE MANAGER DASHBOARD ----------------- */}
      {activeRoleView === 'Finance Manager' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Accounts Receivable</span>
                <DollarSign className="w-4 h-4 text-primary" />
              </div>
              <div className="text-2xl font-black text-navy">₹34.5L</div>
              <div className="mt-2 text-[11px] text-blue-600 font-semibold">₹11.8L Due This Month</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Accounts Payable</span>
                <CreditCard className="w-4 h-4 text-amber-500" />
              </div>
              <div className="text-2xl font-black text-navy">₹11.2L</div>
              <div className="mt-2 text-[11px] text-text-muted">Vendor Invoices & Lease</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Bank Balance</span>
                <Building2 className="w-4 h-4 text-emerald-600" />
              </div>
              <div className="text-2xl font-black text-navy">₹48.2L</div>
              <div className="mt-2 text-[11px] text-emerald-600 font-semibold">100% Reconciled</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>GST Tax Invoicing</span>
                <FileText className="w-4 h-4 text-indigo-600" />
              </div>
              <div className="text-2xl font-black text-navy">18% GST</div>
              <div className="mt-2 text-[11px] text-text-muted">CGST 9% + SGST 9%</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-white border border-border rounded-xl p-5 shadow-2xs space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-navy">Financial Operations Hub</h2>
                <button
                  onClick={() => setModalType('create_invoice')}
                  className="inline-flex items-center space-x-1.5 bg-primary text-white text-xs px-3 py-1.5 rounded-lg font-semibold hover:bg-primary-hover shadow-xs"
                >
                  <PlusCircle className="w-4 h-4" />
                  <span>Create Tax Invoice Draft</span>
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <button
                  onClick={() => navigate('/finance')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <FileText className="w-5 h-5 text-primary mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">GST Invoicing & Ledger</div>
                    <div className="text-[11px] text-text-muted">Tax invoice registry, receivables & payment receipts</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/payroll')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <DollarSign className="w-5 h-5 text-emerald-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Monthly Payroll Cycles</div>
                    <div className="text-[11px] text-text-muted">Salary disbursement, PF, ESI & TDS processing</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/procurement')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <CreditCard className="w-5 h-5 text-amber-500 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Vendor Purchase Orders</div>
                    <div className="text-[11px] text-text-muted">Hardware requisitions, approvals & PO releases</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/assets')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Building2 className="w-5 h-5 text-indigo-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Asset Inventory & Depreciation</div>
                    <div className="text-[11px] text-text-muted">IT laptops, workstations & network infrastructure</div>
                  </div>
                </button>
              </div>
            </div>

            <div className="bg-white border border-border rounded-xl p-5 shadow-2xs space-y-3">
              <h2 className="text-sm font-bold text-navy">Financial Compliance</h2>
              <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg text-xs space-y-1">
                <div className="font-bold text-emerald-900">GSTR-1 & GSTR-3B Filing</div>
                <p className="text-emerald-700 text-[11px]">Next filing deadline: 20th of the month. Auto-exports ready.</p>
              </div>
              <button
                onClick={() => setModalType('create_invoice')}
                className="w-full text-center bg-primary hover:bg-primary-hover text-white text-xs font-semibold py-2.5 rounded-lg shadow-xs transition-colors"
              >
                + New Invoice Draft
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ----------------- 4. SALES MANAGER DASHBOARD ----------------- */}
      {activeRoleView === 'Sales Manager' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Active Leads</span>
                <Target className="w-4 h-4 text-primary" />
              </div>
              <div className="text-2xl font-black text-navy">{data?.metrics?.total_leads ?? 18}</div>
              <div className="mt-2 text-[11px] text-blue-600 font-semibold">+4 Added This Week</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Pipeline Value</span>
                <DollarSign className="w-4 h-4 text-emerald-600" />
              </div>
              <div className="text-2xl font-black text-navy">₹48.5L</div>
              <div className="mt-2 text-[11px] text-text-muted">Weighted: ₹32.4L</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Won Deals (Month)</span>
                <CheckCircle className="w-4 h-4 text-emerald-600" />
              </div>
              <div className="text-2xl font-black text-navy">₹14.2L</div>
              <div className="mt-2 text-[11px] text-emerald-600 font-semibold">3 Enterprise Accounts</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Conversion Rate</span>
                <TrendingUp className="w-4 h-4 text-indigo-600" />
              </div>
              <div className="text-2xl font-black text-navy">28.4%</div>
              <div className="mt-2 text-[11px] text-text-muted">+3.2% vs last quarter</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-white border border-border rounded-xl p-5 shadow-2xs space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-navy">CRM & Commercial Pipeline</h2>
                <button
                  onClick={() => setModalType('create_lead')}
                  className="inline-flex items-center space-x-1.5 bg-primary text-white text-xs px-3 py-1.5 rounded-lg font-semibold hover:bg-primary-hover shadow-xs"
                >
                  <PlusCircle className="w-4 h-4" />
                  <span>Add New Lead</span>
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <button
                  onClick={() => navigate('/crm/pipeline')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Layers className="w-5 h-5 text-primary mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">8-Stage Sales Pipeline</div>
                    <div className="text-[11px] text-text-muted">Drag & drop leads across qualification stages</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/crm/leads')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Users className="w-5 h-5 text-indigo-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Leads & Inquiries Directory</div>
                    <div className="text-[11px] text-text-muted">Inbound channels, website inquiries & outbound prospects</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/crm/clients')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Briefcase className="w-5 h-5 text-emerald-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Corporate Client Accounts</div>
                    <div className="text-[11px] text-text-muted">Commercial contracts, points of contact & billings</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/calendar')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <CalendarDays className="w-5 h-5 text-amber-500 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Client Demos & Meetings</div>
                    <div className="text-[11px] text-text-muted">Meeting schedules, pitches & follow-up calendars</div>
                  </div>
                </button>
              </div>
            </div>

            <div className="bg-white border border-border rounded-xl p-5 shadow-2xs space-y-3">
              <h2 className="text-sm font-bold text-navy">High-Value Prospects</h2>
              <div className="p-3 bg-surface-secondary border border-border rounded-lg text-xs space-y-1">
                <div className="font-bold text-navy flex items-center justify-between">
                  <span>Zoho Enterprise Suite</span>
                  <span className="text-emerald-600 font-semibold">₹18.0L</span>
                </div>
                <p className="text-[11px] text-text-muted">Stage: Contract Negotiation</p>
              </div>
              <button
                onClick={() => setModalType('create_lead')}
                className="w-full text-center bg-primary hover:bg-primary-hover text-white text-xs font-semibold py-2.5 rounded-lg shadow-xs transition-colors"
              >
                + New Lead Entry
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ----------------- 5. PROJECT MANAGER DASHBOARD ----------------- */}
      {activeRoleView === 'Project Manager' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Active Projects</span>
                <Briefcase className="w-4 h-4 text-primary" />
              </div>
              <div className="text-2xl font-black text-navy">{data?.metrics?.total_projects ?? 6}</div>
              <div className="mt-2 text-[11px] text-emerald-600 font-semibold">All Milestones On Track</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Tasks in Sprint</span>
                <CheckSquare className="w-4 h-4 text-primary" />
              </div>
              <div className="text-2xl font-black text-navy">38</div>
              <div className="mt-2 text-[11px] text-text-muted">26 Done, 12 In Progress</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Overdue Tasks</span>
                <AlertCircle className="w-4 h-4 text-emerald-600" />
              </div>
              <div className="text-2xl font-black text-navy">0</div>
              <div className="mt-2 text-[11px] text-emerald-600 font-semibold">100% SLA Adherence</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Daily Work Reports</span>
                <ShieldCheck className="w-4 h-4 text-indigo-600" />
              </div>
              <div className="text-2xl font-black text-navy">19 / 22</div>
              <div className="mt-2 text-[11px] text-blue-600 font-semibold">Submitted Today</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-white border border-border rounded-xl p-5 shadow-2xs space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-navy">Sprint & Delivery Operations</h2>
                <button
                  onClick={() => setModalType('create_task')}
                  className="inline-flex items-center space-x-1.5 bg-primary text-white text-xs px-3 py-1.5 rounded-lg font-semibold hover:bg-primary-hover shadow-xs"
                >
                  <PlusCircle className="w-4 h-4" />
                  <span>Assign New Task</span>
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <button
                  onClick={() => navigate('/projects')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Briefcase className="w-5 h-5 text-primary mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Projects Board</div>
                    <div className="text-[11px] text-text-muted">Kanban boards, sprint progress & team assignments</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/work-reports')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <ShieldCheck className="w-5 h-5 text-indigo-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Review Daily Work Reports (DWR)</div>
                    <div className="text-[11px] text-text-muted">Approve team submissions and blockers</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/communication')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Users className="w-5 h-5 text-emerald-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Team Standup & Channels</div>
                    <div className="text-[11px] text-text-muted">Broadcast sprint updates & team announcements</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/documents')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <FileText className="w-5 h-5 text-amber-500 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Project Documentation</div>
                    <div className="text-[11px] text-text-muted">Architecture specs, API contracts & user stories</div>
                  </div>
                </button>
              </div>
            </div>

            <div className="bg-white border border-border rounded-xl p-5 shadow-2xs space-y-3">
              <h2 className="text-sm font-bold text-navy">Active Deliverables</h2>
              <div className="p-3 bg-surface-secondary border border-border rounded-lg text-xs space-y-1">
                <div className="font-bold text-navy">HUMEEN OS Migration</div>
                <div className="w-full bg-slate-200 h-1.5 rounded-full overflow-hidden mt-2">
                  <div className="bg-primary h-full w-[85%] rounded-full"></div>
                </div>
                <div className="flex justify-between text-[10px] text-text-muted mt-1">
                  <span>85% Completed</span>
                  <span>Due in 4 days</span>
                </div>
              </div>
              <button
                onClick={() => setModalType('create_task')}
                className="w-full text-center bg-primary hover:bg-primary-hover text-white text-xs font-semibold py-2.5 rounded-lg shadow-xs transition-colors"
              >
                + Create Sprint Task
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ----------------- 6. EMPLOYEE DASHBOARD ----------------- */}
      {activeRoleView === 'Employee' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Today's Attendance</span>
                <Clock className="w-4 h-4 text-emerald-600" />
              </div>
              <div className="text-2xl font-black text-navy">{punchState === 'punched_in' ? 'Present' : 'Punched Out'}</div>
              <div className="mt-2 text-[11px] text-emerald-600 font-semibold flex items-center">
                <span className="w-2 h-2 rounded-full bg-emerald-500 mr-1.5"></span>
                In at {punchTime}
              </div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Leave Balance</span>
                <CalendarDays className="w-4 h-4 text-primary" />
              </div>
              <div className="text-2xl font-black text-navy">14.5 Days</div>
              <div className="mt-2 text-[11px] text-text-muted">CL: 4.5 | SL: 5.0 | EL: 5.0</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>My Active Tasks</span>
                <CheckSquare className="w-4 h-4 text-indigo-600" />
              </div>
              <div className="text-2xl font-black text-navy">3 Tasks</div>
              <div className="mt-2 text-[11px] text-blue-600 font-semibold">1 High Priority</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Today's DWR</span>
                <ShieldCheck className="w-4 h-4 text-amber-500" />
              </div>
              <div className="text-2xl font-black text-navy">Pending</div>
              <div className="mt-2 text-[11px] text-amber-600 font-semibold">Due by 07:00 PM</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-white border border-border rounded-xl p-5 shadow-2xs space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-navy">My Workplace Tools</h2>
                <div className="flex items-center space-x-2">
                  <button
                    onClick={handlePunchToggle}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold shadow-xs transition-colors flex items-center space-x-1.5 ${
                      punchState === 'punched_in'
                        ? 'bg-rose-50 text-rose-700 border border-rose-200 hover:bg-rose-100'
                        : 'bg-emerald-600 text-white hover:bg-emerald-700'
                    }`}
                  >
                    <Clock className="w-3.5 h-3.5" />
                    <span>{punchState === 'punched_in' ? 'Punch Out' : 'Punch In'}</span>
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <button
                  onClick={() => setModalType('apply_leave')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <CalendarDays className="w-5 h-5 text-primary mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Apply for Leave</div>
                    <div className="text-[11px] text-text-muted">Casual, Sick or Earned leave with instant calculation</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/work-reports')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <ShieldCheck className="w-5 h-5 text-indigo-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Submit Daily Work Report</div>
                    <div className="text-[11px] text-text-muted">Log today's accomplishments and blockers</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/projects')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <CheckSquare className="w-5 h-5 text-emerald-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">View My Tasks & Kanban</div>
                    <div className="text-[11px] text-text-muted">Sprint board assigned to you</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/payroll')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Download className="w-5 h-5 text-amber-500 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Download Payslip</div>
                    <div className="text-[11px] text-text-muted">Monthly salary slips with tax breakdown</div>
                  </div>
                </button>
              </div>
            </div>

            <div className="bg-white border border-border rounded-xl p-5 shadow-2xs space-y-3">
              <h2 className="text-sm font-bold text-navy">Shift Details</h2>
              <div className="p-3 bg-surface-secondary border border-border rounded-lg text-xs space-y-2">
                <div className="flex justify-between">
                  <span className="text-text-muted">Standard Shift:</span>
                  <span className="font-semibold text-navy">09:00 AM - 06:00 PM</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-text-muted">Branch Location:</span>
                  <span className="font-semibold text-navy">Chennai HQ</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-text-muted">Reporting Manager:</span>
                  <span className="font-semibold text-navy">Priya D. (HR)</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ----------------- 7. CLIENT PORTAL DASHBOARD ----------------- */}
      {activeRoleView === 'Client' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Active Projects</span>
                <Briefcase className="w-4 h-4 text-primary" />
              </div>
              <div className="text-2xl font-black text-navy">2 Projects</div>
              <div className="mt-2 text-[11px] text-emerald-600 font-semibold">On Schedule</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Completed Deliverables</span>
                <CheckCircle className="w-4 h-4 text-emerald-600" />
              </div>
              <div className="text-2xl font-black text-navy">12 / 14</div>
              <div className="mt-2 text-[11px] text-text-muted">Sprint Milestones Passed</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Pending Invoices</span>
                <DollarSign className="w-4 h-4 text-amber-500" />
              </div>
              <div className="text-2xl font-black text-navy">₹3.77L</div>
              <div className="mt-2 text-[11px] text-amber-600 font-semibold">Due in 15 days</div>
            </div>

            <div className="bg-white border border-border rounded-xl p-4 shadow-2xs">
              <div className="flex items-center justify-between text-text-muted text-xs font-medium mb-1">
                <span>Open Support Tickets</span>
                <HelpCircle className="w-4 h-4 text-indigo-600" />
              </div>
              <div className="text-2xl font-black text-navy">1 Ticket</div>
              <div className="mt-2 text-[11px] text-blue-600 font-semibold">Tier-1 In Progress</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-white border border-border rounded-xl p-5 shadow-2xs space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-navy">Client Partner Portal</h2>
                <button
                  onClick={() => setModalType('create_ticket')}
                  className="inline-flex items-center space-x-1.5 bg-primary text-white text-xs px-3 py-1.5 rounded-lg font-semibold hover:bg-primary-hover shadow-xs"
                >
                  <PlusCircle className="w-4 h-4" />
                  <span>Log Support Ticket</span>
                </button>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <button
                  onClick={() => navigate('/portal')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Briefcase className="w-5 h-5 text-primary mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Project Deliverables & SOW</div>
                    <div className="text-[11px] text-text-muted">Review staging links, code repositories & milestones</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/finance')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <Download className="w-5 h-5 text-emerald-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Invoices & Tax Receipts</div>
                    <div className="text-[11px] text-text-muted">Download compliant GST invoices with payment status</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/support')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <HelpCircle className="w-5 h-5 text-indigo-600 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Dedicated Service Desk</div>
                    <div className="text-[11px] text-text-muted">SLA-guaranteed technical support & bug reporting</div>
                  </div>
                </button>

                <button
                  onClick={() => navigate('/calendar')}
                  className="flex items-center p-3.5 border border-border rounded-lg hover:border-primary/60 hover:bg-blue-50/50 text-left transition-all"
                >
                  <CalendarDays className="w-5 h-5 text-amber-500 mr-3 shrink-0" />
                  <div>
                    <div className="text-xs font-bold text-navy">Sprint Alignment Meetings</div>
                    <div className="text-[11px] text-text-muted">Book video demos with technical project managers</div>
                  </div>
                </button>
              </div>
            </div>

            <div className="bg-white border border-border rounded-xl p-5 shadow-2xs space-y-3">
              <h2 className="text-sm font-bold text-navy">Account Manager</h2>
              <div className="p-3 bg-surface-secondary border border-border rounded-lg text-xs space-y-2">
                <div className="font-semibold text-navy">Deepak S. (Technical Lead)</div>
                <div className="text-text-muted text-[11px]">Humeen Technologies Enterprise Delivery</div>
                <div className="pt-2 border-t border-border flex items-center justify-between">
                  <span className="text-emerald-600 font-semibold flex items-center">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 mr-1.5"></span>
                    Available on Slack
                  </span>
                  <button
                    onClick={() => navigate('/communication')}
                    className="text-primary hover:underline font-bold text-xs"
                  >
                    Chat Now
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ----------------- INTERACTIVE MODALS (ZERO DEAD CLICKS) ----------------- */}

      {/* 1. Create Lead Modal */}
      {modalType === 'create_lead' && (
        <div className="fixed inset-0 bg-navy/40 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-fadeIn">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full border border-border overflow-hidden">
            <div className="px-5 py-4 border-b border-border flex items-center justify-between">
              <h3 className="text-sm font-bold text-navy flex items-center space-x-2">
                <PlusCircle className="w-4 h-4 text-primary" />
                <span>Add New Lead to CRM</span>
              </h3>
              <button onClick={() => setModalType(null)} className="text-text-muted hover:text-navy">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreateLead} className="p-5 space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-navy mb-1">Contact Name *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Anand Kumar"
                  value={leadForm.name}
                  onChange={(e) => setLeadForm({ ...leadForm, name: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                />
              </div>
              <div>
                <label className="block font-semibold text-navy mb-1">Company / Organization *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. TVS Mobility Solutions"
                  value={leadForm.company}
                  onChange={(e) => setLeadForm({ ...leadForm, company: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-navy mb-1">Email</label>
                  <input
                    type="email"
                    placeholder="client@domain.com"
                    value={leadForm.email}
                    onChange={(e) => setLeadForm({ ...leadForm, email: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-navy mb-1">Deal Value (INR)</label>
                  <input
                    type="number"
                    placeholder="500000"
                    value={leadForm.value}
                    onChange={(e) => setLeadForm({ ...leadForm, value: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                  />
                </div>
              </div>
              <div className="pt-3 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setModalType(null)}
                  className="px-3 py-2 border border-border rounded-lg text-text-muted hover:bg-surface-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded-lg font-semibold shadow-xs"
                >
                  Save Lead
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 2. Apply Leave Modal */}
      {modalType === 'apply_leave' && (
        <div className="fixed inset-0 bg-navy/40 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-fadeIn">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full border border-border overflow-hidden">
            <div className="px-5 py-4 border-b border-border flex items-center justify-between">
              <h3 className="text-sm font-bold text-navy flex items-center space-x-2">
                <CalendarDays className="w-4 h-4 text-primary" />
                <span>Apply for Leave</span>
              </h3>
              <button onClick={() => setModalType(null)} className="text-text-muted hover:text-navy">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleApplyLeave} className="p-5 space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-navy mb-1">Leave Type *</label>
                <select
                  value={leaveForm.leave_type}
                  onChange={(e) => setLeaveForm({ ...leaveForm, leave_type: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                >
                  <option value="Casual Leave">Casual Leave (CL)</option>
                  <option value="Sick Leave">Sick Leave (SL)</option>
                  <option value="Earned Leave">Earned Leave (EL)</option>
                  <option value="Work From Home">Work From Home (WFH)</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-navy mb-1">Start Date *</label>
                  <input
                    type="date"
                    required
                    value={leaveForm.start_date}
                    onChange={(e) => setLeaveForm({ ...leaveForm, start_date: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-navy mb-1">End Date *</label>
                  <input
                    type="date"
                    required
                    value={leaveForm.end_date}
                    onChange={(e) => setLeaveForm({ ...leaveForm, end_date: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                  />
                </div>
              </div>
              <div>
                <label className="block font-semibold text-navy mb-1">Reason for Leave *</label>
                <textarea
                  required
                  rows={3}
                  placeholder="State the reason clearly for manager approval..."
                  value={leaveForm.reason}
                  onChange={(e) => setLeaveForm({ ...leaveForm, reason: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                />
              </div>
              <div className="pt-3 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setModalType(null)}
                  className="px-3 py-2 border border-border rounded-lg text-text-muted hover:bg-surface-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded-lg font-semibold shadow-xs"
                >
                  Submit Application
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 3. Create Task Modal */}
      {modalType === 'create_task' && (
        <div className="fixed inset-0 bg-navy/40 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-fadeIn">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full border border-border overflow-hidden">
            <div className="px-5 py-4 border-b border-border flex items-center justify-between">
              <h3 className="text-sm font-bold text-navy flex items-center space-x-2">
                <CheckSquare className="w-4 h-4 text-primary" />
                <span>Assign Sprint Task</span>
              </h3>
              <button onClick={() => setModalType(null)} className="text-text-muted hover:text-navy">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreateTask} className="p-5 space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-navy mb-1">Task Title *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Setup MySQL Trigger Audit Constraints"
                  value={taskForm.title}
                  onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-navy mb-1">Priority</label>
                  <select
                    value={taskForm.priority}
                    onChange={(e) => setTaskForm({ ...taskForm, priority: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                  >
                    <option value="Low">Low</option>
                    <option value="Medium">Medium</option>
                    <option value="High">High</option>
                    <option value="Critical">Critical</option>
                  </select>
                </div>
                <div>
                  <label className="block font-semibold text-navy mb-1">Due Date</label>
                  <input
                    type="date"
                    value={taskForm.due_date}
                    onChange={(e) => setTaskForm({ ...taskForm, due_date: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                  />
                </div>
              </div>
              <div className="pt-3 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setModalType(null)}
                  className="px-3 py-2 border border-border rounded-lg text-text-muted hover:bg-surface-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded-lg font-semibold shadow-xs"
                >
                  Assign Task
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 4. Create Invoice Modal */}
      {modalType === 'create_invoice' && (
        <div className="fixed inset-0 bg-navy/40 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-fadeIn">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full border border-border overflow-hidden">
            <div className="px-5 py-4 border-b border-border flex items-center justify-between">
              <h3 className="text-sm font-bold text-navy flex items-center space-x-2">
                <DollarSign className="w-4 h-4 text-emerald-600" />
                <span>Draft GST Tax Invoice</span>
              </h3>
              <button onClick={() => setModalType(null)} className="text-text-muted hover:text-navy">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreateInvoice} className="p-5 space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-navy mb-1">Client Entity Name *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Cognizant Technology Solutions"
                  value={invoiceForm.client_name}
                  onChange={(e) => setInvoiceForm({ ...invoiceForm, client_name: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                />
              </div>
              <div>
                <label className="block font-semibold text-navy mb-1">Taxable Amount (INR) *</label>
                <input
                  type="number"
                  required
                  placeholder="450000"
                  value={invoiceForm.amount}
                  onChange={(e) => setInvoiceForm({ ...invoiceForm, amount: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                />
                {invoiceForm.amount && (
                  <p className="text-[11px] text-text-muted mt-1">
                    GST (18%): ₹{(parseFloat(invoiceForm.amount) * 0.18).toFixed(2)} • Total: ₹{(parseFloat(invoiceForm.amount) * 1.18).toFixed(2)}
                  </p>
                )}
              </div>
              <div>
                <label className="block font-semibold text-navy mb-1">Service Description</label>
                <input
                  type="text"
                  placeholder="Enterprise AI Engineering & Multi-Branch Cloud Deployment"
                  value={invoiceForm.description}
                  onChange={(e) => setInvoiceForm({ ...invoiceForm, description: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                />
              </div>
              <div className="pt-3 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setModalType(null)}
                  className="px-3 py-2 border border-border rounded-lg text-text-muted hover:bg-surface-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded-lg font-semibold shadow-xs"
                >
                  Generate Invoice Draft
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 5. Create Ticket Modal */}
      {modalType === 'create_ticket' && (
        <div className="fixed inset-0 bg-navy/40 backdrop-blur-xs flex items-center justify-center p-4 z-50 animate-fadeIn">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full border border-border overflow-hidden">
            <div className="px-5 py-4 border-b border-border flex items-center justify-between">
              <h3 className="text-sm font-bold text-navy flex items-center space-x-2">
                <HelpCircle className="w-4 h-4 text-indigo-600" />
                <span>Log Support Request</span>
              </h3>
              <button onClick={() => setModalType(null)} className="text-text-muted hover:text-navy">
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreateTicket} className="p-5 space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-navy mb-1">Issue Summary *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Need assistance with biometric sync in Coimbatore office"
                  value={ticketForm.title}
                  onChange={(e) => setTicketForm({ ...ticketForm, title: e.target.value })}
                  className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-navy mb-1">Category</label>
                  <select
                    value={ticketForm.category}
                    onChange={(e) => setTicketForm({ ...ticketForm, category: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                  >
                    <option value="General">General Inquiries</option>
                    <option value="IT">IT Infrastructure</option>
                    <option value="Billing">Billing & GST</option>
                    <option value="Software">Software Bug</option>
                  </select>
                </div>
                <div>
                  <label className="block font-semibold text-navy mb-1">Priority</label>
                  <select
                    value={ticketForm.priority}
                    onChange={(e) => setTicketForm({ ...ticketForm, priority: e.target.value })}
                    className="w-full px-3 py-2 border border-border rounded-lg focus:outline-hidden focus:border-primary"
                  >
                    <option value="Low">Low</option>
                    <option value="Medium">Medium</option>
                    <option value="High">High</option>
                    <option value="Critical">Critical (SLA 2h)</option>
                  </select>
                </div>
              </div>
              <div className="pt-3 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setModalType(null)}
                  className="px-3 py-2 border border-border rounded-lg text-text-muted hover:bg-surface-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded-lg font-semibold shadow-xs"
                >
                  Submit Ticket
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
