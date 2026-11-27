import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useAuthStore } from './stores/authStore';
import { Navbar } from './components/layout/Navbar';
import { Sidebar } from './components/layout/Sidebar';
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

const ProtectedLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const token = useAuthStore((state) => state.token);

  if (!token) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div className="min-h-screen flex flex-col bg-surface-secondary">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6 overflow-y-auto max-w-7xl mx-auto w-full">
          {children}
        </main>
      </div>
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

        {/* Fallback */}
        <Route path="*" element={<ProtectedLayout><DashboardPage /></ProtectedLayout>} />
      </Routes>
    </BrowserRouter>
  );
}
