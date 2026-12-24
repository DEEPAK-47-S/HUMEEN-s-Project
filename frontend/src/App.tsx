import React, { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useAuthStore } from './stores/authStore';
import { Navbar } from './components/layout/Navbar';
import { Sidebar } from './components/layout/Sidebar';
import { MobileNav } from './components/layout/MobileNav';
import { ErrorBoundary } from './components/common/ErrorBoundary';
import { LoginPage } from './pages/LoginPage';
import { DashboardPage } from './pages/DashboardPage';
import { EmployeesPage } from './pages/EmployeesPage';
import { CrmPage } from './pages/crm/CrmPage';
import { ProjectsPage } from './pages/projects/ProjectsPage';
import { ProjectDetailPage } from './pages/projects/ProjectDetailPage';
import { WorkReportsPage } from './pages/projects/WorkReportsPage';
import { AttendancePage } from './pages/attendance/AttendancePage';
import { LeavesPage } from './pages/leaves/LeavesPage';
import { RecruitmentPage } from './pages/hrms/RecruitmentPage';
import { PerformancePage } from './pages/performance/PerformancePage';
import { FounderGuard } from './components/auth/FounderGuard';
import { FounderCommandCenterPage } from './pages/founder/FounderCommandCenterPage';
import { SettingsPage } from './pages/SettingsPage';
import { AgentManagementPage } from './pages/founder/AgentManagementPage';
import { AIChatPage } from './pages/founder/AIChatPage';
import { ApprovalCenterPage } from './pages/founder/ApprovalCenterPage';
import { AIUsagePage } from './pages/founder/AIUsagePage';
import { ExecutionLogPage } from './pages/founder/ExecutionLogPage';
import { SystemHealthPage } from './pages/founder/SystemHealthPage';
import { VoiceAssistantPage } from './pages/founder/VoiceAssistantPage';
import WorkflowOverviewPage from './pages/founder/WorkflowOverviewPage';
import ScheduledJobsPage from './pages/founder/ScheduledJobsPage';
import CompanyOperationsPage from './pages/founder/CompanyOperationsPage';
import { AdminAIConfigPage } from './pages/founder/AdminAIConfigPage';
import { LeadAutomationPage } from './pages/founder/LeadAutomationPage';
import { CompanyManagementPage } from './pages/companies/CompanyManagementPage';
import { FinancePage } from './pages/finance/FinancePage';
import { PayrollPage } from './pages/payroll/PayrollPage';
import { ProcurementPage } from './pages/procurement/ProcurementPage';
import { AssetsInventoryPage } from './pages/assets/AssetsInventoryPage';
import { ClientPortalPage } from './pages/portal/ClientPortalPage';
import { CommunicationPage } from './pages/communication/CommunicationPage';
import { CalendarPage } from './pages/calendar/CalendarPage';
import { SupportDeskPage } from './pages/support/SupportDeskPage';
import { ITManagementPage } from './pages/it/ITManagementPage';
import { DocumentManagementPage } from './pages/documents/DocumentManagementPage';
import { AnalyticsPage } from './pages/analytics/AnalyticsPage';
import { NotFoundPage } from './pages/NotFoundPage';

const ProtectedLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const token = useAuthStore((state) => state.token);
  useEffect(() => {
    if (!token) return;
    const apiBase = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');
    const wsBase = apiBase
      ? apiBase.replace(/^http/, 'ws')
      : `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}`;
    let ws: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout> | null = null;
    const connect = () => {
      try {
        const token = localStorage.getItem('access_token') || '';
        if (!token) return;
        ws = new WebSocket(`${wsBase}/ws/updates?token=${encodeURIComponent(token)}`);
        ws.onmessage = (e) => {
          try {
            window.dispatchEvent(new CustomEvent('humeen:ws', { detail: JSON.parse(e.data) }));
          } catch {
            window.dispatchEvent(new CustomEvent('humeen:ws', { detail: e.data }));
          }
        };
        ws.onclose = () => {
          timer = setTimeout(connect, 5000);
        };
      } catch {}
    };
    connect();
    return () => {
      if (timer) clearTimeout(timer);
      ws?.close();
    };
  }, [token]);

  if (!token) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="h-screen flex flex-col bg-surface-secondary text-text-main antialiased selection:bg-blue-100 selection:text-primary overflow-hidden relative">
      {/* Realistic Slow Wave Background (Light-Black in Light Mode, Luminous Aurora in Dark Mode) */}
      <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden opacity-90 dark:opacity-100 blur-2xl">
        <svg viewBox="0 0 1440 320" preserveAspectRatio="none" className="humeen-wave-layer-1 absolute bottom-0 left-0 w-[200%] h-[58%]">
          <path
            className="fill-slate-900/20 dark:fill-indigo-500/25"
            d="M0,160L60,176C120,192,240,224,360,213.3C480,203,600,149,720,138.7C840,128,960,160,1080,181.3C1200,203,1320,213,1380,218.7L1440,224L1440,320L0,320Z"
          />
        </svg>
        <svg viewBox="0 0 1440 320" preserveAspectRatio="none" className="humeen-wave-layer-2 absolute top-10 left-0 w-[200%] h-[48%]">
          <path
            className="fill-slate-800/15 dark:fill-cyan-500/20"
            d="M0,96L80,117.3C160,139,320,181,480,186.7C640,192,800,160,960,133.3C1120,107,1280,85,1360,74.7L1440,64L1440,0L0,0Z"
          />
        </svg>
      </div>
      <div className="relative z-10 flex flex-col flex-1 overflow-hidden">
      <Navbar />
      <div className="flex flex-1 overflow-hidden relative">
        <Sidebar />
        <main className="flex-1 p-4 md:p-6 pb-24 md:pb-6 overflow-y-auto max-w-7xl mx-auto w-full transition-all">
          <ErrorBoundary>
            {children}
          </ErrorBoundary>
        </main>
      </div>
      </div>
      <MobileNav />
    </div>
  );
};

export default function App() {
  const token = useAuthStore((state) => state.token);

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={token ? <Navigate to="/" replace /> : <LoginPage />} />
        
        <Route path="/" element={<ProtectedLayout><DashboardPage /></ProtectedLayout>} />
        <Route path="/employees" element={<ProtectedLayout><EmployeesPage /></ProtectedLayout>} />

        {/* Phase 2: CRM Routes */}
        <Route path="/crm" element={<ProtectedLayout><CrmPage initialTab="pipeline" /></ProtectedLayout>} />
        <Route path="/crm/dashboard" element={<ProtectedLayout><CrmPage initialTab="overview" /></ProtectedLayout>} />
        <Route path="/crm/leads" element={<ProtectedLayout><CrmPage initialTab="leads" /></ProtectedLayout>} />
        <Route path="/crm/pipeline" element={<ProtectedLayout><CrmPage initialTab="pipeline" /></ProtectedLayout>} />
        <Route path="/crm/clients" element={<ProtectedLayout><CrmPage initialTab="clients" /></ProtectedLayout>} />

        {/* Phase 2: Project Management Routes */}
        <Route path="/projects" element={<ProtectedLayout><ProjectsPage /></ProtectedLayout>} />
        <Route path="/projects/:id" element={<ProtectedLayout><ProjectDetailPage /></ProtectedLayout>} />
        <Route path="/work-reports" element={<ProtectedLayout><WorkReportsPage /></ProtectedLayout>} />

        {/* Phase 3: HRMS, Attendance, Leave & Performance */}
        <Route path="/attendance" element={<ProtectedLayout><AttendancePage /></ProtectedLayout>} />
        <Route path="/leaves" element={<ProtectedLayout><LeavesPage /></ProtectedLayout>} />
        <Route path="/recruitment" element={<ProtectedLayout><RecruitmentPage /></ProtectedLayout>} />
        <Route path="/performance" element={<ProtectedLayout><PerformancePage /></ProtectedLayout>} />

        {/* Stage D: Founder AI Command Center */}
        <Route
          path="/founder"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <FounderCommandCenterPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/agents"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <AgentManagementPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/chat"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <AIChatPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/approvals"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <ApprovalCenterPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/usage"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <AIUsagePage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/executions"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <ExecutionLogPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/health"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <SystemHealthPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/voice"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <VoiceAssistantPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/workflows"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <WorkflowOverviewPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/operations"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <CompanyOperationsPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/schedules"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <ScheduledJobsPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/ai-config"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <AdminAIConfigPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/lead-automation"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <LeadAutomationPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />

        {/* Complete Enterprise Modules (Phase 0 Blueprint & 38-Page PDF) */}
        <Route path="/companies" element={<ProtectedLayout><CompanyManagementPage /></ProtectedLayout>} />
        <Route path="/finance" element={<ProtectedLayout><FinancePage /></ProtectedLayout>} />
        <Route path="/payroll" element={<ProtectedLayout><PayrollPage /></ProtectedLayout>} />
        <Route path="/procurement" element={<ProtectedLayout><ProcurementPage /></ProtectedLayout>} />
        <Route path="/assets" element={<ProtectedLayout><AssetsInventoryPage /></ProtectedLayout>} />
        <Route path="/portal" element={<ProtectedLayout><ClientPortalPage /></ProtectedLayout>} />
        <Route path="/communication" element={<ProtectedLayout><CommunicationPage /></ProtectedLayout>} />
        <Route path="/calendar" element={<ProtectedLayout><CalendarPage /></ProtectedLayout>} />
        <Route path="/support" element={<ProtectedLayout><SupportDeskPage /></ProtectedLayout>} />
        <Route path="/it" element={<ProtectedLayout><ITManagementPage /></ProtectedLayout>} />
        <Route path="/documents" element={<ProtectedLayout><DocumentManagementPage /></ProtectedLayout>} />
        <Route path="/analytics" element={<ProtectedLayout><AnalyticsPage /></ProtectedLayout>} />
        <Route path="/settings" element={<ProtectedLayout><SettingsPage /></ProtectedLayout>} />
        <Route path="/automation" element={<ProtectedLayout><WorkflowOverviewPage /></ProtectedLayout>} />

        {/* Canonical Founder Redirects for Legacy / Alternative Routes */}
        <Route path="/founder/command-center" element={<Navigate to="/founder" replace />} />
        <Route path="/founder/ai-chat" element={<Navigate to="/founder/chat" replace />} />
        <Route path="/founder/conversations" element={<Navigate to="/founder/chat" replace />} />
        <Route path="/founder/ai-usage" element={<Navigate to="/founder/usage" replace />} />

        <Route
          path="/ai"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <FounderCommandCenterPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />
        <Route
          path="/founder/*"
          element={
            <ProtectedLayout>
              <FounderGuard>
                <NotFoundPage />
              </FounderGuard>
            </ProtectedLayout>
          }
        />

        {/* Fallback 404 */}
        <Route path="*" element={<ProtectedLayout><NotFoundPage /></ProtectedLayout>} />
      </Routes>
    </BrowserRouter>
  );
}
